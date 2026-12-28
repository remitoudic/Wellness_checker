from odoo import fields
from odoo.exceptions import AccessError
from odoo.tests.common import TransactionCase, new_test_user


class TestWellnessPrivacy(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.employee = new_test_user(cls.env, login="wellness_employee")
        cls.colleague = new_test_user(cls.env, login="wellness_colleague")
        cls.manager = new_test_user(
            cls.env,
            login="wellness_manager",
            groups="hr_wellness_check.group_wellness_manager",
        )

    def _wizard(self, **vals):
        return self.env["wellness.check.wizard"].with_user(self.employee).create(vals)

    def test_employee_can_submit(self):
        before = self.env["wellness.check"].search([])
        wizard = self._wizard(mood_score=3, q1_answer="private")
        wizard.action_submit()
        check = self.env["wellness.check"].search([]) - before
        self.assertEqual(check.q1_answer, "private")
        self.assertEqual(check.mood_score, 3)
        self.assertFalse(wizard.sudo().exists(), "The signed copy must be deleted")
        self.assertEqual(
            self.employee.last_hr_wellness_check_date, fields.Date.context_today(check)
        )

    def test_employee_can_skip(self):
        before = self.env["wellness.check"].search_count([])
        wizard = self._wizard(q1_answer="draft")
        wizard.action_skip()
        self.assertEqual(self.env["wellness.check"].search_count([]), before)
        self.assertFalse(wizard.sudo().exists())
        self.assertFalse(
            self.env["res.users"].with_user(self.employee).check_wellness_prompt()
        )

    def test_no_author_or_time_stored(self):
        log_columns = {"create_uid", "create_date", "write_uid", "write_date"}
        self.assertFalse(log_columns & set(self.env["wellness.check"]._fields))
        self.env.cr.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_name = 'wellness_check'"
        )
        self.assertFalse(log_columns & {row[0] for row in self.env.cr.fetchall()})

    def test_submit_leaves_no_timestamp_on_user(self):
        self.env.cr.execute(
            "UPDATE res_users SET write_date = '2020-01-01' WHERE id = %s",
            (self.employee.id,),
        )
        self.employee.invalidate_recordset()
        self._wizard(mood_score=3).action_submit()
        self.env.flush_all()
        self.env.cr.execute(
            "SELECT write_date FROM res_users WHERE id = %s", (self.employee.id,)
        )
        self.assertEqual(str(self.env.cr.fetchone()[0].date()), "2020-01-01")

    def test_employee_has_no_access_to_responses(self):
        check = self.env["wellness.check"].create({"q1_answer": "private"})
        Check = self.env["wellness.check"].with_user(self.colleague)
        with self.assertRaises(AccessError):
            check.with_user(self.colleague).read(["q1_answer"])
        with self.assertRaises(AccessError):
            Check.search([])
        with self.assertRaises(AccessError):
            Check.create({"mood_score": 1})
        with self.assertRaises(AccessError):
            self.env["wellness.dashboard"].with_user(self.colleague).search([])

    def test_wizard_is_private(self):
        wizard = self._wizard(q1_answer="private")
        self.assertTrue(wizard._transient)
        with self.assertRaises(AccessError):
            wizard.with_user(self.colleague).read(["q1_answer"])

    def test_manager_can_read_responses(self):
        check = self.env["wellness.check"].create({"q1_answer": "hello"})
        self.assertEqual(check.with_user(self.manager).q1_answer, "hello")
        dashboard = self.env.ref("hr_wellness_check.wellness_dashboard_singleton")
        self.assertTrue(dashboard.with_user(self.manager).read(["avg_mood_today"]))
