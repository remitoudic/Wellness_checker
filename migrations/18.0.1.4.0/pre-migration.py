def migrate(cr, version):
    """Protect the default questions, which HR may have edited, from upgrades."""
    if not version:
        return
    cr.execute(
        """
        UPDATE ir_model_data
           SET noupdate = TRUE
         WHERE module = 'hr_wellness_check'
           AND model = 'wellness.question'
        """
    )
