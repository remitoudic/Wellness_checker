import json
from datetime import timedelta

from psycopg2 import IntegrityError

from odoo import fields
from odoo.exceptions import AccessError
from odoo.tests.common import TransactionCase, new_test_user
from odoo.tools import mute_logger


class TestWellnessThreshold(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.manager = new_test_user(
            cls.env,
            login="wellness_manager",
            groups="hr_wellness_check.group_wellness_manager,base.group_allow_export",
        )
        cls.Check = cls.env["wellness.check"]
        cls.Check.search([]).unlink()
        cls.ManagerCheck = cls.Check.with_user(cls.manager)
        cls.dashboard = cls.env.ref(
            "hr_wellness_check.wellness_dashboard_singleton"
        ).with_user(cls.manager)
        cls.today = fields.Date.context_today(cls.dashboard)

    def _add(self, count, days_ago=0):
        checks = self.Check.create(
            [{"mood_score": 8, "date": self.today - timedelta(days=days_ago)}] * count
        )
        self.env.invalidate_all()
        return checks

    def test_hidden_below_minimum(self):
        checks = self._add(4)
        self.assertFalse(self.ManagerCheck.search([]))
        self.assertEqual(self.ManagerCheck.search_count([]), 0)
        self.assertFalse(
            self.ManagerCheck._read_group([], ["sentiment"], ["mood_score:avg"])
        )
        with self.assertRaises(AccessError):
            checks.with_user(self.manager).read(["mood_score"])
        with self.assertRaises(AccessError):
            checks.with_user(self.manager).export_data(["mood_score"])
        self.assertEqual(self.dashboard.responses_today, 4)
        self.assertEqual(self.dashboard.min_responses, 5)
        self.assertFalse(self.dashboard.pulse_date)
        self.assertEqual(self.dashboard.avg_mood_today, 0)
        self.assertEqual(json.loads(self.dashboard.history_graph)[0]["values"], [])

    def test_shown_from_minimum(self):
        checks = self._add(5)
        self.assertEqual(self.ManagerCheck.search([]), checks)
        self.assertEqual(checks.with_user(self.manager)[0].mood_score, 8)
        self.assertEqual(self.dashboard.pulse_date, self.today)
        self.assertEqual(self.dashboard.avg_mood_today, 8)

    def test_each_day_counts_separately(self):
        self._add(4)
        visible = self._add(5, days_ago=1)
        self.assertEqual(self.ManagerCheck.search([]), visible)
        self.assertEqual(self.dashboard.pulse_date, self.today - timedelta(days=1))
        self.assertEqual(
            self.Check.search([("threshold_reached", "=", False)]),
            self.Check.search([]) - visible,
        )

    def test_manager_cannot_change_responses(self):
        """Adding or moving responses would get around the minimum."""
        checks = self._add(5).with_user(self.manager)
        for operation in ("create", "write", "unlink"):
            with self.assertRaises(AccessError):
                checks.check_access(operation)

    def test_manager_changes_minimum(self):
        self._add(4)
        Config = self.env["wellness.config"].with_user(self.manager)
        self.assertEqual(Config.create({}).min_responses, 5)
        Config.create({"min_responses": 4}).action_save()
        self.env.invalidate_all()
        self.assertEqual(self.ManagerCheck.search_count([]), 4)

    @mute_logger("odoo.sql_db")
    def test_minimum_has_a_floor(self):
        with self.assertRaises(IntegrityError), self.env.cr.savepoint():
            self.env["wellness.config"].create({"min_responses": 2})
        params = self.env["ir.config_parameter"]
        for value, expected in (("1", 3), ("0", 3), ("abc", 5), ("7", 7)):
            params.set_param("hr_wellness_check.min_responses", value)
            self.assertEqual(self.Check._get_min_responses(), expected)

    def test_employee_cannot_open_settings(self):
        employee = new_test_user(self.env, login="wellness_employee")
        with self.assertRaises(AccessError):
            self.env["wellness.config"].with_user(employee).create({})
