import os
import redis


def get_redis_client():
    """
    Return a Redis client using the configured Redis URL.
    """
    return redis.from_url(
        os.environ["REDIS_URL"],
        decode_responses=True
    )


def get_active_session_count(cursor, redis_client, college_id):
    """
    Get the active-session count from Redis.

    Redis avoids running COUNT(*) against PostgreSQL on every request,
    which reduces database load and improves response time.
    """
    key = f"college:{college_id}:active_sessions"

    cached_count = redis_client.get(key)

    if cached_count is not None:
        return int(cached_count)

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM tool_sessions ts
        JOIN students s ON ts.student_id = s.student_id
        WHERE s.college_id = %s
        AND ts.status = 'REQUESTED'
        """,
        (college_id,)
    )

    count = cursor.fetchone()[0]

    redis_client.set(key, count)

    return count


def increment_active_session_count(redis_client, college_id):
    """
    Increment the cached active-session count after a successful request.
    """
    key = f"college:{college_id}:active_sessions"
    return redis_client.incr(key)
