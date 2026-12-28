import datetime

from odoo import _, api, fields, models
from odoo.exceptions import UserError

MIN_RESPONSES_PARAM = "hr_wellness_check.min_responses"
MIN_RESPONSES_DEFAULT = 5
# Below this, results always say too much about individuals
MIN_RESPONSES_FLOOR = 3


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

    threshold_reached = fields.Boolean(
        compute="_compute_threshold_reached",
        search="_search_threshold_reached",
        help="Whether enough people responded that day to show the results. "
        "A record rule hides all other responses.",
    )

    _sql_constraints = [
        (
            "mood_score_range",
            "CHECK(mood_score BETWEEN 1 AND 10)",
            "The mood score must be between 1 and 10.",
        ),
    ]

    def _compute_display_name(self):
        for record in self:
            record.display_name = _("Anonymous Response")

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
    def _get_min_responses(self):
        """Return how many responses a day needs before its results are shown."""
        value = (
            self.env["ir.config_parameter"]
            .sudo()
            .get_param(MIN_RESPONSES_PARAM, MIN_RESPONSES_DEFAULT)
        )
        try:
            return max(int(value), MIN_RESPONSES_FLOOR)
        except (TypeError, ValueError):
            return MIN_RESPONSES_DEFAULT

    @api.model
    def _get_visible_dates(self):
        groups = self.sudo()._read_group(
            [("date", "!=", False)],
            groupby=["date:day"],
            having=[("__count", ">=", self._get_min_responses())],
        )
        return [day for (day,) in groups]

    def _compute_threshold_reached(self):
        dates = set(self._get_visible_dates())
        for record in self:
            record.threshold_reached = record.date in dates

    def _search_threshold_reached(self, operator, value):
        if operator not in ("=", "!="):
            raise UserError(_("Unsupported search on the minimum of responses."))
        dates = self._get_visible_dates()
        if (operator == "=") == bool(value):
            return [("date", "in", dates)]
        return ["|", ("date", "=", False), ("date", "not in", dates)]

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
