import os
import psycopg2

from flask import Blueprint, request, jsonify

from services.account_service import get_validated_student
from services.license_service import reserve_college_license
from models.session import create_session


sessions_bp = Blueprint("sessions", __name__)


@sessions_bp.route("/sessions", methods=["POST"])
def create_tool_session():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "A JSON request body is required"
        }), 400

    student_id = data.get("student_id")
    tool_name = data.get("tool_name")

    if student_id is None or tool_name is None:
        return jsonify({
            "status": "error",
            "message": "student_id and tool_name are required"
        }), 400

    if isinstance(student_id, bool) or not isinstance(student_id, int) or student_id <= 0:
        return jsonify({
            "status": "error",
            "message": "student_id must be a positive integer"
        }), 400

    if not isinstance(tool_name, str) or not tool_name.strip():
        return jsonify({
            "status": "error",
            "message": "tool_name must be a non-empty string"
        }), 400

    tool_name = tool_name.strip()

    if len(tool_name) > 100:
        return jsonify({
            "status": "error",
            "message": "tool_name must not exceed 100 characters"
        }), 400

    conn = None

    try:
        conn = psycopg2.connect(os.environ["DATABASE_URL"])

        with conn:
            with conn.cursor() as cursor:

                # 1. Validate the student account
                student, error = get_validated_student(
                    cursor, student_id
                )

                if error:
                    return jsonify({
                        "status": "error",
                        "message": error
                    }), 403 if student_id else 404

                # 2. Reserve a college license
                success, error = reserve_college_license(
                    cursor, student["college_id"]
                )

                if not success:
                    return jsonify({
                        "status": "error",
                        "message": error
                    }), 409

                # 3. Create the session
                session = create_session(
                    cursor,
                    student["student_id"],
                    tool_name
                )

        # The transaction commits when the with block exits.
        return jsonify({
            "status": "success",
            "message": "Session created successfully",
            "data": session
        }), 201

    except KeyError:
        return jsonify({
            "status": "error",
            "message": "DATABASE_URL is not configured"
        }), 500

    except psycopg2.Error:
        return jsonify({
            "status": "error",
            "message": "A database error occurred while creating the session"
        }), 500

    finally:
        if conn is not None:
            conn.close()
