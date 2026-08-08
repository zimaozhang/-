"""SSE event formatting for job progress."""

from __future__ import annotations

import json

from .models import JobEvent


def build_sse_event(event: JobEvent) -> str:
    """Format a JobEvent as an SSE-compliant string.

    Format:
        id: {sequence}
        event: {event_type}
        data: {json_payload}

    """
    data = {
        "sequence": event.sequence,
        "type": event.event_type,
        "timestamp": event.timestamp,
        "message": event.message,
    }
    if event.data:
        data.update(event.data)

    lines = [
        f"id: {event.sequence}",
        f"event: {event.event_type}",
        f"data: {json.dumps(data, ensure_ascii=False)}",
        "",
    ]
    return "\n".join(lines)
