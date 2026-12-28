from psycopg2 import IntegrityError

from odoo import fields
from odoo.tests.common import TransactionCase, new_test_user
from odoo.tools import mute_logger


class TestWellnessCheck(TransactionCase):
    def setUp(self):
        super(TestWellnessCheck, self).setUp()
        self.User = self.env["res.users"]
        self.Check = self.env["wellness.check"]

        # Use an existing internal user or create one
        self.test_user = self.User.create(
            {
                "name": "Test Wellness User",
                "login": "test_wellness_user",
                "email": "test@wellness.com",
                "groups_id": [(4, self.env.ref("base.group_user").id)],
            }
        )

    def test_sentiment_boundaries(self):
        expected = {
            1: "sad",
            4: "sad",
            5: "neutral",
            7: "neutral",
            8: "happy",
            10: "happy",
        }
        for score, sentiment in expected.items():
            with self.subTest(score=score):
                check = self.Check.create({"mood_score": score})
                self.assertEqual(check.sentiment, sentiment)

    def test_sentiment_ignores_answers(self):
        check = self.Check.create({"mood_score": 6, "q1_answer": "great, happy, love"})
        self.assertEqual(check.sentiment, "neutral")

    @mute_logger("odoo.sql_db")
    def test_score_out_of_range(self):
        for model in ("wellness.check", "wellness.check.wizard"):
            for score in (-1, 0, 11, 999):
                with self.subTest(model=model, score=score):
                    with self.assertRaises(IntegrityError), self.env.cr.savepoint():
                        self.env[model].create({"mood_score": score})

    def test_user_prompt_logic(self):
        """Test the logic that determines if a user should see the prompt."""
        # Initially, the user should be prompted
        self.assertTrue(
            self.test_user.with_user(self.test_user).check_wellness_prompt()
        )

        # After completing a check
        self.test_user.last_hr_wellness_check_date = fields.Date.today()
        self.assertFalse(
            self.test_user.with_user(self.test_user).check_wellness_prompt()
        )

        # On a new day, they should be prompted again
        self.test_user.last_hr_wellness_check_date = fields.Date.subtract(
            fields.Date.today(), days=1
        )
        self.assertTrue(
            self.test_user.with_user(self.test_user).check_wellness_prompt()
        )

    def test_prompt_is_for_internal_users_only(self):
        portal = new_test_user(
            self.env, login="wellness_portal", groups="base.group_portal"
        )
        self.assertFalse(self.User.with_user(portal).check_wellness_prompt())

    def test_prompt_script_is_loaded(self):
        paths = self.env["ir.asset"]._get_asset_paths("web.assets_backend", {})
        self.assertIn(
            "/hr_wellness_check/static/src/js/hr_wellness_check_service.esm.js",
            [path[0] for path in paths],
        )

    def test_questionnaire_ordering(self):
        """Test the sequence ordering of wellness questions."""
        Quest = self.env["wellness.question"]
        Quest.create({"name": "Rare Question", "sequence": 999})
        Quest.create({"name": "First Question", "sequence": 1})

        ordered = Quest.search([], limit=1)
        self.assertEqual(ordered.name, "First Question")
