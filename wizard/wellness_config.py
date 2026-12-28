from odoo import api, fields, models

from ..models.hr_wellness_check import MIN_RESPONSES_FLOOR, MIN_RESPONSES_PARAM


class WellnessConfig(models.TransientModel):
    """Settings for Wellness Managers, who cannot open the general settings."""

    _name = "wellness.config"
    _description = "Wellness Settings"

    min_responses = fields.Integer(
        string="Minimum Number of Responses",
        required=True,
        default=lambda self: self.env["wellness.check"]._get_min_responses(),
        help="Results of a day stay hidden until this many people have responded.",
    )

    _sql_constraints = [
        (
            "min_responses_floor",
            f"CHECK(min_responses >= {MIN_RESPONSES_FLOOR})",
            "At least 3 responses are needed to protect anonymity.",
        ),
    ]

    @api.depends("min_responses")
    def _compute_display_name(self):
        for record in self:
            record.display_name = self._description

    def action_save(self):
        self.ensure_one()
        self.env["ir.config_parameter"].sudo().set_param(
            MIN_RESPONSES_PARAM, self.min_responses
        )
        return {"type": "ir.actions.act_window_close"}
