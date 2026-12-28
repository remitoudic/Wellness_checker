from odoo import _, api, fields, models
from odoo.exceptions import UserError


class ResUsers(models.Model):
    """
    Extension of res.users to manage login-based wellness prompts.

    The system tracks the date of the last wellness check completed
    by each user. This ensures that employees are not prompted more
    than once per calendar day.
    """

    _inherit = "res.users"

    last_hr_wellness_check_date = fields.Date(
        string="Last Wellness Check Date",
        help=(
            "The most recent date the user completed a sentiment check. "
            "Used to throttle daily popups."
        ),
        groups="base.group_system",
    )

    last_wellness_submit_date = fields.Date(
        string="Last Wellness Response Date",
        help="Used to accept one response per day. Not linked to the response.",
        groups="base.group_system",
    )

    def _mark_wellness_check_done(self, submitted=False):
        """Store today's date without updating the user's write_date.

        The exact time of a check-in, compared with the order of the responses,
        could reveal who wrote which one.

        :param submitted: whether a response is sent, which is allowed once a day
        """
        self.ensure_one()
        today = fields.Date.context_today(self)
        fnames = ["last_hr_wellness_check_date", "last_wellness_submit_date"]
        self.flush_recordset(fnames)
        if submitted:
            # Checked and set in one query, so that two tabs cannot both send
            self.env.cr.execute(
                """
                UPDATE res_users
                   SET last_hr_wellness_check_date = %(today)s,
                       last_wellness_submit_date = %(today)s
                 WHERE id = %(user_id)s
                   AND (last_wellness_submit_date IS NULL
                        OR last_wellness_submit_date < %(today)s)
                """,
                {"today": today, "user_id": self.id},
            )
            if not self.env.cr.rowcount:
                raise UserError(_("You have already checked in today. Thank you!"))
        else:
            self.env.cr.execute(
                "UPDATE res_users SET last_hr_wellness_check_date = %s WHERE id = %s",
                (today, self.id),
            )
        self.invalidate_recordset(fnames)

    def _has_submitted_wellness_today(self):
        self.ensure_one()
        last = self.sudo().last_wellness_submit_date
        return bool(last and last >= fields.Date.context_today(self))

    @api.model
    def check_wellness_prompt(self):
        """
        Frontend Trigger Logic.

        Called by the JavaScript bridge during the Odoo web client boot sequence.
        Returns True if:
        1. The user is logged in (not a public/portal user).
        2. The user has not yet completed a check today.
        """
        # Portal and public users are not employees
        if not self.env.user._is_internal():
            return False

        today = fields.Date.context_today(self)

        # Check if the prompt is required for the current session
        if (
            not self.env.user.last_hr_wellness_check_date
            or self.env.user.last_hr_wellness_check_date < today
        ):
            return True

        return False
