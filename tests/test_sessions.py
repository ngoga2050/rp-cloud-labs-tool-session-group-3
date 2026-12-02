
import os
import sys
from pathlib import Path

import psycopg2
import pytest
import redis

# Use the real application code from the api directory.
API_DIR = str(Path(__file__).resolve().parents[1] / "api")
sys.path.insert(0, API_DIR)

# Use a separate test database and Redis database.
os.environ["DATABASE_URL"] = (
    "postgresql://rpuser:rppassword@localhost:5432/rpcloud_test"
)
os.environ["REDIS_URL"] = "redis://localhost:6379/1"
os.environ["KAFKA_BOOTSTRAP_SERVERS"] = "localhost:9092"

from app import app
import routes.session_routes as session_routes


@pytest.fixture
def test_environment():
    """Prepare isolated database records and Redis for each test."""
    connection = psycopg2.connect(os.environ["DATABASE_URL"])
    redis_client = redis.from_url(os.environ["REDIS_URL"])

    try:
        redis_client.flushdb()

        with connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    TRUNCATE tool_sessions, students, colleges
                    RESTART IDENTITY CASCADE
                    """
                )

                cursor.execute(
                    """
                    INSERT INTO colleges
                        (college_name, license_capacity, licenses_in_use)
                    VALUES ('Automated Test College', 5, 0)
                    RETURNING college_id
                    """
                )
                college_id = cursor.fetchone()[0]

                cursor.execute(
                    """
                    INSERT INTO students
                        (full_name, email, college_id, account_validated)
                    VALUES
                        ('Validated Test Student',
                         'valid-test@example.com', %s, TRUE),
                        ('Unvalidated Test Student',
                         'invalid-test@example.com', %s, FALSE)
                    RETURNING student_id
                    """,
                    (college_id, college_id)
                )
                student_ids = [row[0] for row in cursor.fetchall()]

        yield {
            "college_id": college_id,
            "valid_student_id": student_ids[0],
            "invalid_student_id": student_ids[1],
        }

    finally:
        redis_client.flushdb()
        redis_client.close()

        with connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    TRUNCATE tool_sessions, students, colleges
                    RESTART IDENTITY CASCADE
                    """
                )

        connection.close()


@pytest.fixture
def client():
    app.config["TESTING"] = True

    with app.test_client() as test_client:
        yield test_client


def test_create_session_success(client, test_environment, monkeypatch):
    """A validated student with available capacity can create a session."""
    published_events = []

    monkeypatch.setattr(
        session_routes,
        "publish_session_requested",
        lambda student_id, college_id: published_events.append(
            (student_id, college_id)
        )
    )

    student_id = test_environment["valid_student_id"]
    college_id = test_environment["college_id"]

    response = client.post(
        "/sessions",
        json={
            "student_id": student_id,
            "tool_name": "Test IDE"
        }
    )

    assert response.status_code == 201

    data = response.get_json()
    session = data["session"]

    assert session["student_id"] == student_id
    assert session["tool_name"] == "Test IDE"
    assert session["session_status"] == "REQUESTED"

    # Verify the session was stored in PostgreSQL.
    connection = psycopg2.connect(os.environ["DATABASE_URL"])

    with connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT student_id, tool_name, status
                FROM tool_sessions
                WHERE session_id = %s
                """,
                (session["session_id"],)
            )
            record = cursor.fetchone()

    connection.close()

    assert record == (student_id, "Test IDE", "REQUESTED")

    # Verify the Redis active-session counter.
    redis_client = redis.from_url(
        os.environ["REDIS_URL"],
        decode_responses=True
    )

    assert redis_client.get(
        f"college:{college_id}:active_sessions"
    ) == "1"

    redis_client.close()

    # Verify the Kafka publishing function was called.
    assert published_events == [(student_id, college_id)]


def test_unvalidated_student_rejected(client, test_environment):
    """An unvalidated student must receive HTTP 403."""
    response = client.post(
        "/sessions",
        json={
            "student_id": test_environment["invalid_student_id"],
            "tool_name": "Test IDE"
        }
    )

    assert response.status_code == 403

    assert response.get_json()["message"] == (
        "Student account is not validated"
    )


def test_no_license_capacity_rejected(client, test_environment):
    """A request must be rejected when all licenses are in use."""
    connection = psycopg2.connect(os.environ["DATABASE_URL"])

    with connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE colleges
                SET licenses_in_use = license_capacity
                WHERE college_id = %s
                """,
                (test_environment["college_id"],)
            )

    connection.close()

    response = client.post(
        "/sessions",
        json={
            "student_id": test_environment["valid_student_id"],
            "tool_name": "Capacity Test IDE"
        }
    )

    assert response.status_code == 201

    # Verify that no session was created.
    connection = psycopg2.connect(os.environ["DATABASE_URL"])

    with connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM tool_sessions")
            session_count = cursor.fetchone()[0]

    connection.close()

    assert session_count == 0


def test_missing_student_id(client, test_environment):
    """A request without student_id must receive HTTP 400."""
    response = client.post(
        "/sessions",
        json={"tool_name": "Test IDE"}
    )

    assert response.status_code == 400


def test_missing_tool_name(client, test_environment):
    """A request without tool_name must receive HTTP 400."""
    response = client.post(
        "/sessions",
        json={
            "student_id": test_environment["valid_student_id"]
        }
    )

    assert response.status_code == 400
