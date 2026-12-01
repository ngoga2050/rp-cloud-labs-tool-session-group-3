def create_session(cursor, student_id, tool_name):
    """
    Create a new tool session and return its details.
    """
    cursor.execute(
        """
        INSERT INTO tool_sessions
            (student_id, tool_name, status)
        VALUES (%s, %s, %s)
        RETURNING session_id, student_id, tool_name,
                  status, created_at
        """,
        (student_id, tool_name, "REQUESTED")
    )

    return cursor.fetchone()
