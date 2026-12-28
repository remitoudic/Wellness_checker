def migrate(cr, version):
    """The dashboard figures are now computed: drop the stored copies."""
    if not version:
        return
    cr.execute(
        """
        ALTER TABLE wellness_dashboard
            DROP COLUMN IF EXISTS participation_today,
            DROP COLUMN IF EXISTS avg_mood_today,
            DROP COLUMN IF EXISTS sign_today,
            DROP COLUMN IF EXISTS happy_percent,
            DROP COLUMN IF EXISTS neutral_percent,
            DROP COLUMN IF EXISTS sad_percent
        """
    )
