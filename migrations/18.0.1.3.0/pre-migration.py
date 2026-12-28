def migrate(cr, version):
    """Bring old scores within 1-10 and apply the score-only sentiment."""
    if not version:
        return
    cr.execute(
        """
        UPDATE wellness_check
           SET mood_score = LEAST(GREATEST(COALESCE(mood_score, 5), 1), 10)
        """
    )
    cr.execute(
        """
        UPDATE wellness_check
           SET sentiment = CASE WHEN mood_score >= 8 THEN 'happy'
                                WHEN mood_score >= 5 THEN 'neutral'
                                ELSE 'sad' END
        """
    )
    # Unfinished drafts could block the new constraint
    cr.execute(
        "DELETE FROM wellness_check_wizard "
        "WHERE mood_score IS NULL OR mood_score NOT BETWEEN 1 AND 10"
    )
