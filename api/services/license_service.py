def reserve_college_license(cursor, college_id):
 feature/project-management

    """
    Lock the college record and reserve one available license.
    This prevents concurrent requests from exceeding capacity.
    """
 main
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
 feature/project-management
        return False

        return False, "College not found"
 main

    capacity, in_use = college

    if in_use >= capacity:
 feature/project-management
        return False

        return False, "No available licenses for this college"
 main

    cursor.execute(
        """
        UPDATE colleges
        SET licenses_in_use = licenses_in_use + 1
        WHERE college_id = %s
        """,
        (college_id,)
    )

 feature/project-management
    return True

    return True, None
 main
