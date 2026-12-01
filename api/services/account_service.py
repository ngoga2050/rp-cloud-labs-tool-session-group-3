 feature/project-management
def get_student_account(cursor, student_id):

def get_validated_student(cursor, student_id):
    """
    Check whether a student exists and their account is validated.
    """
 main
    cursor.execute(
        """
        SELECT student_id, college_id, account_validated
        FROM students
        WHERE student_id = %s
        """,
        (student_id,)
    )

 feature/project-management
    return cursor.fetchone()

    student = cursor.fetchone()

    if student is None:
        return None, "Student not found"

    if not student[2]:
        return None, "Student account is not validated"

    return {
        "student_id": student[0],
        "college_id": student[1]
    }, None
 main
