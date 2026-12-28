import json
from datetime import timedelta

from odoo import _, fields, models
from odoo.tools import format_date

HISTORY_DAYS = 30


class WellnessDashboard(models.Model):
    """
    Single record that shows aggregated wellness figures to Wellness Managers.

    Everything is computed when the dashboard is opened, nothing is stored.
    """

    _name = "wellness.dashboard"
    _description = "Wellness Snapshot Aggregator"

    pulse_date = fields.Date(
        string="Figures For",
        compute="_compute_pulse",
        help="The most recent day with enough responses.",
    )
    responses_today = fields.Integer(compute="_compute_pulse")
    min_responses = fields.Integer(compute="_compute_pulse")
    participation_today = fields.Integer(
        string="Participants", compute="_compute_pulse"
    )
    avg_mood_today = fields.Float(
        string="Daily Mood Score", digits=(12, 1), compute="_compute_pulse"
    )
    sign_today = fields.Char(string="Pulse Sign", compute="_compute_pulse")
    happy_percent = fields.Integer(string="Happy %", compute="_compute_pulse")
    neutral_percent = fields.Integer(string="Neutral %", compute="_compute_pulse")
    sad_percent = fields.Integer(string="Sad %", compute="_compute_pulse")
    history_graph = fields.Text(
        string="Mood History",
        compute="_compute_history_graph",
        help="Average mood per day, in the format of the dashboard_graph widget.",
    )

    def _compute_display_name(self):
        for record in self:
            record.display_name = _("Wellness Dashboard")

    def _compute_pulse(self):
        Check = self.env["wellness.check"]
        today = fields.Date.context_today(self)
        # The number of responses is no secret, only their content is
        self.responses_today = Check.sudo().search_count([("date", "=", today)])
        self.min_responses = Check._get_min_responses()
        pulse_date = Check.search(
            [("date", "<=", today), ("threshold_reached", "=", True)],
            order="date desc",
            limit=1,
        ).date
        groups = self.env["wellness.check"]._read_group(
            [("date", "=", pulse_date), ("threshold_reached", "=", True)],
            groupby=["sentiment"],
            aggregates=["__count", "mood_score:sum"],
        )
        count = {sentiment: number for sentiment, number, _score in groups}
        total = sum(count.values())
        score = sum(group_score for _sentiment, _number, group_score in groups)
        happy, neutral, sad = (count.get(s, 0) for s in ("happy", "neutral", "sad"))
        happy_percent = round(100 * happy / total) if total else 0
        sad_percent = round(100 * sad / total) if total else 0
        self.pulse_date = pulse_date
        self.participation_today = total
        self.avg_mood_today = score / total if total else 0.0
        self.sign_today = "+" if happy > sad else "-" if sad > happy else "="
        self.happy_percent = happy_percent
        self.sad_percent = sad_percent
        # The remainder, so that the three always add up to 100
        self.neutral_percent = max(100 - happy_percent - sad_percent, 0) if total else 0

    def _compute_history_graph(self):
        today = fields.Date.context_today(self)
        groups = self.env["wellness.check"]._read_group(
            [
                ("date", ">", today - timedelta(days=HISTORY_DAYS)),
                ("date", "<=", today),
                ("threshold_reached", "=", True),
            ],
            groupby=["date:day"],
            aggregates=["mood_score:avg"],
            order="date:day",
        )
        values = [
            {
                "label": format_date(self.env, day, date_format="d MMM"),
                "value": round(average, 1),
                "type": "past",
            }
            for day, average in groups
        ]
        self.history_graph = json.dumps([{"key": _("Average mood"), "values": values}])
