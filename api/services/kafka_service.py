import json
import os
from datetime import datetime, timezone

from kafka import KafkaProducer


def publish_session_requested(student_id, college_id):
    producer = KafkaProducer(
        bootstrap_servers=os.environ.get(
            "KAFKA_BOOTSTRAP_SERVERS",
            "localhost:9092"
        ).split(","),
        value_serializer=lambda value: json.dumps(value).encode("utf-8"),
        acks="all",
        retries=3
    )

    event = {
        "event_type": "SessionRequested",
        "student_id": student_id,
        "college_id": college_id,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

    try:
        producer.send("session-events", value=event).get(timeout=10)
    finally:
        producer.close(timeout=10)

    return event
