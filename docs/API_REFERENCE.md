# RP-Cloud Labs Tool-Session Service
## API Reference and Technical Documentation

### 1. Project Overview

The Tool-Session Service is a Flask-based REST API that allows validated students to request access to learning tools such as Python IDEs and database environments.

The system uses:
- **Flask:** Provides the REST API.
- **PostgreSQL:** Stores students, colleges, and tool sessions.
- **Redis:** Caches active-session counts per college.
- **Apache Kafka:** Publishes events when sessions are successfully requested.
- **Flyway:** Manages database schema migrations.

### 2. API Reference

#### Create a Tool Session

| Property | Description |
|---|---|
| Endpoint | `/sessions` |
| HTTP method | `POST` |
| Content-Type | `application/json` |
| Purpose | Request a new tool session |

**Request body:**

```json
{
  "student_id": 1,
  "tool_name": "Python IDE"
}
```

**Successful response – HTTP 201:**

```json
{
  "session_id": 4,
  "student_id": 1,
  "tool_name": "Python IDE",
  "status": "REQUESTED",
  "created_at": "2026-12-01T14:00:49.594071+00:00"
}
```

The returned session ID and creation time are examples.

#### Possible HTTP responses

| Status | Meaning |
|---|---|
| 201 | Session successfully created |
| 400 | Invalid or missing request data |
| 403 | Student account is not validated |
| 409 | College has no available license capacity |
| 503 | Kafka event publishing failed after session creation |

### 3. How to Test the API

Start the services:

```bash
docker compose up -d --build
```

Send a request using curl:

```bash
curl -i -X POST http://localhost:5000/sessions \
-H "Content-Type: application/json" \
-d '{"student_id": 1, "tool_name": "Python IDE"}'
```

A successful request should return HTTP 201.

### 4. Redis Usage

Redis is used to cache the current active-session count for each college.

The cache key follows this format:

```text
college:{college_id}:active_sessions
```

For example:

```text
college:1:active_sessions
```

**How it works:**

1. The API checks Redis for the college's active-session count.
2. If the value is cached, it is retrieved from Redis.
3. If the cache is missing, the API calculates the count from PostgreSQL and stores it in Redis.
4. After a session is successfully created, the cached count is incremented.

**Why Redis is used:**

Caching reduces repeated database COUNT queries, lowers PostgreSQL workload, and improves response time.

### 5. Kafka Usage

Apache Kafka is used to publish session-request events.

**Topic name:**

```text
session-events
```

When a session is successfully created, the API publishes a `SessionRequested` event.

**Example event:**

```json
{
  "event_type": "SessionRequested",
  "student_id": 1,
  "college_id": 1,
  "timestamp": "2026-12-01T14:00:49.851231+00:00"
}
```

**How it works:**

1. The API validates the student account.
2. It checks college license availability.
3. It creates the session in PostgreSQL.
4. It increments the Redis active-session count.
5. It publishes the event to Kafka.

**Why Kafka is used:**

Kafka allows other services to receive session-request notifications asynchronously without requiring them to be called directly by the API.

### 6. Database and Migration Management

PostgreSQL stores the project data, including:

- Colleges and their license capacity.
- Student account validation information.
- Tool-session records and their statuses.

Flyway manages database schema changes using versioned SQL migration files in:

```text
flyway/sql/
```

### 7. Running and Checking the Services

Start all services:

```bash
docker compose up -d
```

Check service status:

```bash
docker compose ps
```

Check API logs:

```bash
docker compose logs api
```

Check Kafka events:

```bash
docker exec -it rp-cloud-kafka /opt/kafka/bin/kafka-console-consumer.sh \
--bootstrap-server localhost:9092 \
--topic session-events \
--from-beginning
```

### 8. Important Notes for New Developers

- Work on a separate feature branch.
- Do not commit directly to `main`.
- Submit changes through Pull Requests.
- Request at least one teammate's review before merging.
- Run syntax checks and relevant tests before submitting a Pull Request.
- Keep database migrations versioned.
- Do not commit passwords, API keys, or other secrets.

### 9. Conclusion

This documentation explains the main API endpoint and the responsibilities of PostgreSQL, Redis, Kafka, and Flyway. It helps new developers understand the service, run it locally, test session creation, and contribute safely to the project.
