def get_student_account(cursor, student_id):
    """
    Retrieve a student's ID, college ID, and account validation status.
    """
    cursor.execute(
        """
        SELECT student_id, college_id, account_validated
        FROM students
        WHERE student_id = %s
        """,
        (student_id,)
    )
    return cursor.fetchone()
