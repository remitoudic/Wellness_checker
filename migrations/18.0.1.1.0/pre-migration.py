def migrate(cr, version):
    """Permanently remove everything that links old responses to their author."""
    if not version:
        return
    cr.execute(
        """
        ALTER TABLE wellness_check
            DROP COLUMN IF EXISTS create_uid,
            DROP COLUMN IF EXISTS create_date,
            DROP COLUMN IF EXISTS write_uid,
            DROP COLUMN IF EXISTS write_date
        """
    )
    # The old wizard was a permanent model and kept a signed copy of the answers.
    cr.execute("DELETE FROM wellness_check_wizard")
    # Shuffle the ids: their order could be compared with user timestamps.
    cr.execute(
        """
        WITH shuffled AS (
            SELECT id,
                   (SELECT max(id) FROM wellness_check)
                       + row_number() OVER (ORDER BY random()) AS new_id
              FROM wellness_check
        )
        UPDATE wellness_check c
           SET id = s.new_id
          FROM shuffled s
         WHERE c.id = s.id
        """
    )
    cr.execute(
        """
        SELECT setval('wellness_check_id_seq', max(id))
          FROM wellness_check
        HAVING max(id) IS NOT NULL
        """
    )
