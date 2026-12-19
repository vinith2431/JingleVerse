"""Groq adapter. Send only the existing aggregate planner request."""

import json
import os
import urllib.request
from .provider import SYSTEM_PROMPT, build_request

source = "groq"
MODEL = "openai/gpt-oss-20b"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def api_key():
    if os.getenv("GROQ_PARAMETER"):
        import boto3
        from botocore.config import Config

        client = boto3.client(
            "ssm",
            config=Config(
                connect_timeout=2, read_timeout=2, retries={"total_max_attempts": 1}
            ),
        )
        return client.get_parameter(
            Name=os.environ["GROQ_PARAMETER"], WithDecryption=True
        )["Parameter"]["Value"].strip()
    return os.environ["GROQ_API_KEY"].strip()


def invoke_plan(request, *, greeting=False):
    key = api_key()
    if not key:
        raise ValueError("Missing Groq key")
    catalog = request["catalog"]
    counts = request["vibeCounts"]
    maximum = max(counts.values())
    tones = [
        tone for tone in catalog["tones"] if counts.get(tone, 0) == maximum
    ] or catalog["tones"]

    fields = {
        "warmupId": {"type": "string", "enum": [x["id"] for x in catalog["warmups"]]},
        "quizPackId": {
            "type": "string",
            "enum": [x["id"] for x in catalog["quizPacks"]],
        },
        "questionCount": {
            "type": "integer",
            "enum": (
                [1]
                if request["duration"] == "short"
                else [4] if request["duration"] == "long" else [1, 2]
            ),
        },
        "ornamentPromptId": {
            "type": "string",
            "enum": [x["id"] for x in catalog["ornamentPrompts"]],
        },
        "tone": {"type": "string", "enum": tones},
    }

    if greeting:
        fields["greeting"] = {"type": "string"}
    intro = (
        " Include a short friendly one-line Santa greeting matching the mood under 100 characters without names or links."
        if greeting
        else ""
    )
    body = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
                + intro
                + " Match activities to the most popular participant vibe. Prefer matching warmups, quiz packs and ornament prompts. For competitive standard parties prefer two questions.",
            },
            {"role": "user", "content": json.dumps(request)},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "party_plan",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": fields,
                    "required": list(fields),
                    "additionalProperties": False,
                },
            },
        },
        "reasoning_effort": "low",
        "max_completion_tokens": 1024,
    }
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={
            "Authorization": "Bearer " + key,
            "Content-Type": "application/json",
            "User-Agent": "JingleVerse/1.0",
        },
    )
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=7) as response:
        result = json.loads(response.read(65536))
    return json.loads(result["choices"][0]["message"]["content"])
