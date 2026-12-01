def reserve_college_license(cursor, college_id):
    """
    Lock the college record and reserve one available license.
    This prevents concurrent requests from exceeding capacity.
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
        return False, "College not found"

    capacity, in_use = college

    if in_use >= capacity:
        return False, "No available licenses for this college"

    cursor.execute(
        """
        UPDATE colleges
        SET licenses_in_use = licenses_in_use + 1
        WHERE college_id = %s
        """,
        (college_id,)
    )

    return True, None
