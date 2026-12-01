def create_session(cursor, student_id, tool_name):
 feature/project-management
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

    """
    Create a new tool session.
    """
    cursor.execute(
        
        INSERT INTO tool_sessions (
            student_id,
            tool_name,
            status
        )
        VALUES (%s, %s, 'REQUESTED')
        RETURNING session_id, student_id, tool_name, status, created_at
        """,
        (student_id, tool_name)
    )

    session = cursor.fetchone()

    return {
        "session_id": session[0],
        "student_id": session[1],
        "tool_name": session[2],
        "status": session[3],
        "created_at": session[4].isoformat()
    }
 main
