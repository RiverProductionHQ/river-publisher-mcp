"""Local companion to the hosted River Publisher MCP connection."""

import re
import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import Field

app = FastMCP(
    "River Publisher Planner",
    instructions="Local previews only. No account access. Never claim a draft was saved or sent.",
)
safe = ToolAnnotations(
    readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False
)
Caption = Annotated[str, Field(min_length=1, max_length=20000)]


def utc(dt):
    return dt.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def nonempty(value):
    if not value.strip():
        raise ValueError("Text cannot be blank.")
    return value.strip()


@app.tool(annotations=safe)
def river_local_caption(
    content: Caption, limit: Annotated[int, Field(ge=1, le=20000)] = 2200
) -> dict:
    """Check a caption against a caller-selected character budget. Counts Unicode code points, not platform rules."""
    nonempty(content)
    tags = re.findall(r"(?<![\w#])#(\w+)", content)
    seen = set()
    repeated = []
    for tag in tags:
        key = tag.casefold()
        if key in seen and key not in repeated:
            repeated.append(key)
        seen.add(key)
    return {
        "characters": len(content),
        "remaining": limit - len(content),
        "fits": len(content) <= limit,
        "hashtags": tags,
        "repeated_tags": repeated,
        "links": len(re.findall(r"https?://\S+", content, re.IGNORECASE)),
    }


@app.tool(annotations=safe)
def river_local_calendar(
    start: str,
    zone: str,
    count: Annotated[int, Field(ge=1, le=31)] = 7,
    every_days: Annotated[int, Field(ge=1, le=365)] = 1,
) -> list[dict]:
    """Preview recurring dates in an IANA zone at a fixed wall time, e.g. 2030-01-02T18:30 and Asia/Yekaterinburg. Ambiguous times require a different slot."""
    try:
        local = datetime.strptime(start, "%Y-%m-%dT%H:%M")
        tz = ZoneInfo(zone)
    except (ValueError, ZoneInfoNotFoundError):
        raise ValueError(
            "Use YYYY-MM-DDTHH:MM and an IANA zone such as Europe/Berlin."
        ) from None
    slots = []
    for i in range(count):
        naive = local + timedelta(days=i * every_days)
        dt = naive.replace(tzinfo=tz)
        if dt.utcoffset() != dt.replace(fold=1).utcoffset():
            raise ValueError(
                f"{naive} is missing or ambiguous in {zone}. Choose another time."
            )
        slots.append({"local": dt.isoformat(timespec="minutes"), "utc": utc(dt)})
    return slots


@app.tool(annotations=safe)
def river_local_campaign_link(
    url: Annotated[str, Field(max_length=2048)], source: str, medium: str, campaign: str
) -> str:
    """Add three campaign tags without opening the URL. Existing unrelated parameters and fragments are preserved."""
    parts = urlsplit(url)
    if (
        parts.scheme != "https"
        or not parts.hostname
        or parts.username is not None
        or any(ch.isspace() for ch in url)
    ):
        raise ValueError("Use a public HTTPS URL with no credentials or spaces.")
    tags = {"utm_source": source, "utm_medium": medium, "utm_campaign": campaign}
    params = [
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if k.lower() not in tags
    ]
    params.extend((k, nonempty(v)) for k, v in tags.items())
    return urlunsplit(parts._replace(query=urlencode(params)))


@app.tool(annotations=safe)
def river_local_draft_preview(
    channel_id: Annotated[str, Field(min_length=1, max_length=200)],
    content: Caption,
    date: str,
    reference: Annotated[str, Field(min_length=1, max_length=80)],
) -> dict:
    """Prepare arguments for the separate hosted river_create_draft tool. Use an ISO time with offset and a unique stable reference. Never writes or schedules."""
    stamp = datetime.fromisoformat(date)
    if stamp.tzinfo is None or stamp.microsecond:
        raise ValueError(
            "Provide a time with an explicit UTC offset and whole seconds."
        )
    request_id = str(
        uuid.uuid5(uuid.NAMESPACE_URL, "river-draft/" + nonempty(reference))
    )
    nonempty(content)
    return {
        "saved": False,
        "tool": "river_create_draft",
        "arguments": {
            "channel_id": nonempty(channel_id),
            "content": content,
            "request_id": request_id,
            "date": utc(stamp),
        },
    }


if __name__ == "__main__":
    app.run(transport="stdio")
