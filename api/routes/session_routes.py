
import os
import logging
from contextlib import closing

import psycopg2
from flask import Blueprint, jsonify, request

from services.account_service import get_student_account
from services.license_service import reserve_college_license
from models.session import create_session


# Create session Blueprint
sessions_bp = Blueprint("sessions", __name__)


# POST endpoint for creating a new session
@sessions_bp.route("/sessions", methods=["POST"])
def create_new_session():

    # Get data from the request
    data = request.get_json(silent=True) or {}

    student_id = data.get("student_id")
    tool_name = data.get("tool_name")

    # Validate student ID
    if (
        not isinstance(student_id, int)
        or isinstance(student_id, bool)
        or student_id <= 0
    ):
        return jsonify({
            "status": "error",
            "message": "A valid student_id is required"
        }), 400

    # Validate tool name
    if not isinstance(tool_name, str) or not tool_name.strip():
        return jsonify({
            "status": "error",
            "message": "A valid tool_name is required"
        }), 400

    tool_name = tool_name.strip()

    if len(tool_name) > 100:
        return jsonify({
            "status": "error",
            "message": "Tool name must not exceed 100 characters"
        }), 400

    try:
        # Connect to PostgreSQL database
        with closing(
            psycopg2.connect(os.environ["DATABASE_URL"])
        ) as connection:

            # Start database transaction
            with connection:
                with connection.cursor() as cursor:

                    # STEP 1: Check whether the student exists
                    student = get_student_account(
                        cursor,
                        student_id
                    )

                    if student is None:
                        return jsonify({
                            "status": "error",
                            "message": "Student not found"
                        }), 404

                    actual_student_id, college_id, account_validated = student

                    # STEP 2: Check whether the account is validated
                    if not account_validated:
                        return jsonify({
                            "status": "error",
                            "message": "Student account is not validated"
                        }), 403

                    # STEP 3: Check and reserve college license capacity
                    license_available = reserve_college_license(
                        cursor,
                        college_id
                    )

                    if not license_available:
                        return jsonify({
                            "status": "error",
                            "message": "No remaining license capacity"
                        }), 409

                    # STEP 4: Insert a new session record
                    session = create_session(
                        cursor,
                        actual_student_id,
                        tool_name
                    )

        # STEP 5: Return successful response after transaction commits
        session_id, student_id, tool_name, status, created_at = session

        return jsonify({
            "status": "success",
            "message": "Session created successfully",
            "session": {
                "session_id": session_id,
                "student_id": student_id,
                "tool_name": tool_name,
                "session_status": status,
                "created_at": created_at.isoformat()
            }
        }), 201

    except psycopg2.Error:
        logging.exception("Database error while creating session")

        return jsonify({
            "status": "error",
            "message": "A database error occurred while creating the session"
        }), 500

    except KeyError:
        logging.exception("DATABASE_URL environment variable is missing")

        return jsonify({
            "status": "error",
            "message": "Database configuration is missing"
        }), 500
