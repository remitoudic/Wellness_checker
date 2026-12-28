import json
from datetime import timedelta
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import AccessError
from odoo.tests.common import TransactionCase, new_test_user


class TestWellnessDashboard(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.manager = new_test_user(
            cls.env,
            login="wellness_manager",
            groups="hr_wellness_check.group_wellness_manager",
        )
        cls.employee = new_test_user(cls.env, login="wellness_employee")
        cls.Check = cls.env["wellness.check"]
        cls.Check.search([]).unlink()
        # The minimum number of responses has its own tests
        cls.startClassPatcher(
            patch.object(type(cls.Check), "_get_min_responses", lambda self: 1)
        )
        cls.dashboard = cls.env.ref(
            "hr_wellness_check.wellness_dashboard_singleton"
        ).with_user(cls.manager)
        cls.today = fields.Date.context_today(cls.dashboard)

    def _add(self, *scores, days_ago=0):
        date = self.today - timedelta(days=days_ago)
        self.Check.create([{"mood_score": score, "date": date} for score in scores])
        self.dashboard.invalidate_recordset()

    def test_figures(self):
        self._add(10, 9, 5, 3)
        self.assertEqual(self.dashboard.pulse_date, self.today)
        self.assertEqual(self.dashboard.participation_today, 4)
        self.assertEqual(self.dashboard.avg_mood_today, 6.8)
        self.assertEqual(self.dashboard.sign_today, "+")
        self.assertEqual(self.dashboard.happy_percent, 50)
        self.assertEqual(self.dashboard.neutral_percent, 25)
        self.assertEqual(self.dashboard.sad_percent, 25)

    def test_sign(self):
        self._add(10, 2)
        self.assertEqual(self.dashboard.sign_today, "=")
        self._add(2)
        self.assertEqual(self.dashboard.sign_today, "-")

    def test_percentages_add_up(self):
        self._add(10, 5, 2)
        self.assertEqual(
            self.dashboard.happy_percent
            + self.dashboard.neutral_percent
            + self.dashboard.sad_percent,
            100,
        )

    def test_falls_back_to_latest_day(self):
        self._add(8, days_ago=5)
        self._add(2, days_ago=2)
        self.assertEqual(self.dashboard.pulse_date, self.today - timedelta(days=2))
        self.assertEqual(self.dashboard.participation_today, 1)

    def test_empty(self):
        self.dashboard.invalidate_recordset()
        self.assertFalse(self.dashboard.pulse_date)
        self.assertEqual(self.dashboard.participation_today, 0)
        self.assertEqual(self.dashboard.avg_mood_today, 0)
        self.assertEqual(json.loads(self.dashboard.history_graph)[0]["values"], [])

    def test_history(self):
        self._add(1, days_ago=40)
        self._add(4, 6, days_ago=2)
        self._add(9)
        values = json.loads(self.dashboard.history_graph)[0]["values"]
        self.assertEqual([value["value"] for value in values], [5, 9])

    def test_dashboard_is_read_only(self):
        self.dashboard.check_access("read")
        for operation in ("write", "create", "unlink"):
            with self.assertRaises(AccessError):
                self.dashboard.check_access(operation)

    def test_menus(self):
        def visible(user):
            menus = self.env["ir.ui.menu"].with_user(user)._visible_menu_ids()
            names = ("dashboard", "report", "config", "questions")
            return {
                name
                for name in names
                if self.env.ref(f"hr_wellness_check.menu_wellness_{name}").id in menus
            }

        checkin = self.env.ref("hr_wellness_check.menu_hr_wellness_checkin")
        self.assertFalse(visible(self.employee))
        self.assertIn(
            checkin.id,
            self.env["ir.ui.menu"].with_user(self.employee)._visible_menu_ids(),
        )
        self.assertEqual(
            visible(self.manager), {"dashboard", "report", "config", "questions"}
        )
