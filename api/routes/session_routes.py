
import os
import logging
from contextlib import closing

import psycopg2
import redis
from kafka.errors import KafkaError
from flask import Blueprint, jsonify, request

from services.account_service import get_student_account
from services.license_service import reserve_college_license
from models.session import create_session
from services.redis_service import (
    get_redis_client,
    get_active_session_count,
    increment_active_session_count,
)
from services.kafka_service import publish_session_requested

sessions_bp = Blueprint("sessions", __name__)


@sessions_bp.route("/sessions", methods=["POST"])
def create_new_session():
    data = request.get_json(silent=True) or {}

    student_id = data.get("student_id")
    tool_name = data.get("tool_name")

    # Validate student_id
    if (
        not isinstance(student_id, int)
        or isinstance(student_id, bool)
        or student_id <= 0
    ):
        return jsonify({
            "status": "error",
            "message": "A valid student_id is required"
        }), 400

    # Validate tool_name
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
        redis_client = get_redis_client()

        with closing(
            psycopg2.connect(os.environ["DATABASE_URL"])
        ) as connection:

            with connection:
                with connection.cursor() as cursor:

                    # Check that the student exists and the account is validated.
                    student = get_student_account(cursor, student_id)

                    if student is None:
                        return jsonify({
                            "status": "error",
                            "message": "Student not found"
                        }), 404

                    (
                        actual_student_id,
                        college_id,
                        account_validated
                    ) = student

                    if not account_validated:
                        return jsonify({
                            "status": "error",
                            "message": "Student account is not validated"
                        }), 403

                    # Read the cached active-session count from Redis.
                    get_active_session_count(
                        cursor,
                        redis_client,
                        college_id
                    )

                    # PostgreSQL remains authoritative for license capacity.
                    license_available = reserve_college_license(
                        cursor,
                        college_id
                    )

                    if not license_available:
                        return jsonify({
                            "status": "error",
                            "message": "No remaining license capacity"
                        }), 409

                    # Create the session inside the database transaction.
                    session = create_session(
                        cursor,
                        actual_student_id,
                        tool_name
                    )

        # The database transaction has committed successfully.
        # Increment Redis after successful session creation.
        increment_active_session_count(
            redis_client,
            college_id
        )

        # Publish the event after the session has been committed.
        # Kafka receives the student ID, college ID, and timestamp.
        publish_session_requested(
            actual_student_id,
            college_id
        )

        (
            session_id,
            session_student_id,
            session_tool_name,
            status,
            created_at
        ) = session

        return jsonify({
            "status": "success",
            "message": "Session created successfully",
            "session": {
                "session_id": session_id,
                "student_id": session_student_id,
                "tool_name": session_tool_name,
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

    except redis.RedisError:
        logging.exception("Redis error while processing session")
        return jsonify({
            "status": "error",
            "message": "Redis cache error occurred"
        }), 500

    except KafkaError:
        logging.exception("Kafka event publishing failed")
        return jsonify({
            "status": "error",
            "message": "Session was created, but Kafka event publishing failed"
        }), 503

    except KeyError:
        logging.exception("Required environment variable is missing")
        return jsonify({
            "status": "error",
            "message": "Database or Redis configuration is missing"
        }), 500
