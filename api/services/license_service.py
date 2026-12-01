def reserve_college_license(cursor, college_id):
    """
    Lock the college record and reserve one available license.
    """
    cursor.execute(
        """
        SELECT license_capacity, licenses_in_use
        FROM colleges
        WHERE college_id = %s
        FOR UPDATE
        """,
        (college_id,)
    )

    college = cursor.fetchone()

    if college is None:
        return False

    capacity, in_use = college

    if in_use >= capacity:
        return False

    cursor.execute(
        """
        UPDATE colleges
        SET licenses_in_use = licenses_in_use + 1
        WHERE college_id = %s
        """,
        (college_id,)
    )

    return True
