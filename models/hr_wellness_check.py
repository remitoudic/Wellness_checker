import datetime

from odoo import api, fields, models


class WellnessCheck(models.Model):
    """
    Anonymous Wellness Check-in Record.

    This model stores daily sentiment feedback from employees. To maintain
    strict anonymity, this model is deliberately NOT linked to the res.users
    or hr.employee models via Many2one fields. Access logging is disabled too,
    as it would store the author and the exact time of each response.

    The sentiment is derived from the mood score alone, to provide HR with
    aggregate insights into workplace morale.
    """

    _name = "wellness.check"
    _description = "Anonymous Wellness Check-in"
    _order = "date desc"
    _log_access = False

    date = fields.Date(
        default=fields.Date.context_today,
        readonly=True,
        help="The date when the pulse check was completed.",
    )

    # Questions as they were asked, so that later changes do not affect them
    q1_question = fields.Char("Question 1", readonly=True)
    q2_question = fields.Char("Question 2", readonly=True)
    q3_question = fields.Char("Question 3", readonly=True)

    # Answers to the daily survey
    q1_answer = fields.Text("Answer 1")
    q2_answer = fields.Text("Answer 2")
    q3_answer = fields.Text("Answer 3")

    mood_score = fields.Integer(
        "Mood Score (1-10)",
        default=5,
        aggregator="avg",
        help="Self-reported numerical mood score from 1 (lowest) to 10 (highest).",
    )

    sentiment = fields.Selection(
        [("happy", "Happy"), ("neutral", "Neutral"), ("sad", "Sad")],
        compute="_compute_sentiment",
        store=True,
        help="Morale derived from the mood score: sad 1-4, neutral 5-7, happy 8-10.",
    )

    _sql_constraints = [
        (
            "mood_score_range",
            "CHECK(mood_score BETWEEN 1 AND 10)",
            "The mood score must be between 1 and 10.",
        ),
    ]

    @api.depends("mood_score")
    def _compute_sentiment(self):
        """1-4 is sad, 5-7 is neutral and 8-10 is happy."""
        for record in self:
            if record.mood_score >= 8:
                record.sentiment = "happy"
            elif record.mood_score >= 5:
                record.sentiment = "neutral"
            else:
                record.sentiment = "sad"

    @api.model
    def get_wellness_stats(self):
        """
        Computed KPIs for the Odoo Management Dashboard.

        Calculates:
        - Participation Today: Count of checks received today.
        - Avg Mood Score Today: Continuous metric for current daily morale.
        - 3-Day Trend: Qualitative assessment comparing recent avg vs previous.

        Returns a dictionary for the OWL dashboard component.
        """
        today = fields.Date.today()
        three_days_ago = today - datetime.timedelta(days=3)
        six_days_ago = today - datetime.timedelta(days=6)

        # Calculate participation metrics
        today_records = self.search([("date", "=", today)])
        participation_today = len(today_records)

        # Average mood calculation
        avg_mood_today = (
            sum(today_records.mapped("mood_score")) / participation_today
            if participation_today > 0
            else 0
        )

        # Sign of the day: + if happy > sad, - if sad > happy
        happy_count = len(today_records.filtered(lambda r: r.sentiment == "happy"))
        sad_count = len(today_records.filtered(lambda r: r.sentiment == "sad"))

        if happy_count > sad_count:
            sign = "+"
        elif sad_count > happy_count:
            sign = "-"
        else:
            sign = "="

        # Trend analysis logic
        last_3_days = self.search(
            [("date", ">", three_days_ago), ("date", "<=", today)]
        )
        prev_3_days = self.search(
            [("date", ">", six_days_ago), ("date", "<=", three_days_ago)]
        )

        last_avg = (
            sum(last_3_days.mapped("mood_score")) / len(last_3_days)
            if last_3_days
            else 0
        )
        prev_avg = (
            sum(prev_3_days.mapped("mood_score")) / len(prev_3_days)
            if prev_3_days
            else 0
        )

        trend = "stable"
        if last_avg > prev_avg + 0.5:
            trend = "up"
        elif last_avg < prev_avg - 0.5:
            trend = "down"

        return {
            "participation_today": participation_today,
            "avg_mood_today": round(avg_mood_today, 1),
            "trend": trend,
            "sign": sign,
            "trend_label": (
                f"{'+' if last_avg >= prev_avg else ''}"
                f"{round(last_avg - prev_avg, 1)} pts"
            ),
        }
