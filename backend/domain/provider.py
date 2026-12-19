import json
import os
from typing import Any

from domain_port import DomainError

from domain.catalog import catalog_summary_for_planner

SYSTEM_PROMPT = (
    "You are Santa's party planner for JingleVerse. "
    "Select a valid warmupId, quizPackId, questionCount, ornamentPromptId, and tone "
    "using ONLY IDs from the provided catalog. "
    "If duration is 'long', questionCount MUST be 4. If duration is 'short', questionCount MUST be 1. "
    "If duration is 'standard', questionCount MUST be 1 or 2. "
    "Respond with a single JSON object and no extra text."
)


def build_request(
    aggregate: dict[str, Any],
    duration: str,
    catalog: dict[str, Any],
) -> dict[str, Any]:
    """Build a key-free, PII-free planning request for Bedrock or a fake provider."""
    vibe_counts = {
        "cozy": int(aggregate.get("cozy", 0)),
        "playful": int(aggregate.get("playful", 0)),
        "competitive": int(aggregate.get("competitive", 0)),
    }
    return {
        "roomSize": sum(vibe_counts.values()),
        "vibeCounts": vibe_counts,
        "duration": duration,
        "catalog": catalog_summary_for_planner(catalog),
    }


def _extract_json_text(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if len(lines) >= 2 and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned


def invoke_plan(
    request: dict[str, Any],
    *,
    model_id: str | None = None,
    region: str | None = None,
) -> dict[str, Any]:
    """Invoke Amazon Bedrock Converse once with bounded timeouts and no retries."""
    resolved_model = (model_id or os.getenv("BEDROCK_MODEL_ID", "")).strip()
    resolved_region = (region or os.getenv("BEDROCK_REGION", "")).strip()

    if not resolved_model or not resolved_region:
        raise DomainError("UNAVAILABLE", "Bedrock planner is not configured", 503)

    try:
        import boto3
        from botocore.config import Config

        client = boto3.client(
            "bedrock-runtime",
            region_name=resolved_region,
            config=Config(
                connect_timeout=3,
                read_timeout=8,
                retries={"max_attempts": 1},
            ),
        )
        response = client.converse(
            modelId=resolved_model,
            system=[{"text": SYSTEM_PROMPT}],
            messages=[
                {
                    "role": "user",
                    "content": [{"text": json.dumps(request, separators=(",", ":"))}],
                }
            ],
            inferenceConfig={"maxTokens": 256, "temperature": 0.2},
        )
        blocks = response["output"]["message"]["content"]
        text_parts = [block["text"] for block in blocks if isinstance(block, dict) and "text" in block]
        parsed = json.loads(_extract_json_text("\n".join(text_parts)))
    except Exception as exc:
        raise DomainError("UNAVAILABLE", "Bedrock planner invocation failed", 503) from exc

    if not isinstance(parsed, dict):
        raise DomainError("UNAVAILABLE", "Bedrock planner returned non-object JSON", 503)
    return parsed


class FakePlannerProvider:
    """Offline test double simulating Bedrock success, invalid output, or timeout."""

    def __init__(self, response: Any = None, error: Exception | None = None):
        self.response = response
        self.error = error
        self.requests: list[dict[str, Any]] = []

    def build_request(
        self,
        aggregate: dict[str, Any],
        duration: str,
        catalog: dict[str, Any],
    ) -> dict[str, Any]:
        return build_request(aggregate, duration, catalog)

    def invoke_plan(self, request: dict[str, Any]) -> Any:
        self.requests.append(request)
        if self.error is not None:
            raise self.error
        return self.response