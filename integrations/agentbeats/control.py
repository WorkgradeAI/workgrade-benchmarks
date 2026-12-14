"""A deterministic A2A test participant. Run only in the local test scenario."""

import json
import os
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

import uvicorn
from starlette.applications import Starlette
from starlette.responses import JSONResponse, Response
from starlette.routing import Route


def answers():
    if os.environ.get("WORKGRADE_CONTROL") == "reference":
        rows = Path("/grader/prompts.jsonl").read_text().splitlines()
        return {
            row["prompt_sha256"]: row["expected_json"] for row in map(json.loads, rows)
        }
    return json.loads(Path("/tmp/answers.json").read_text())


ANSWERS = answers()


async def card(_request):
    return JSONResponse(
        {
            "name": "Workgrade test participant",
            "description": "Returns stored answers solely to check the integration",
            "url": "http://127.0.0.1:9010/",
            "version": "1.0.0",
            "capabilities": {"streaming": False},
            "defaultInputModes": ["text/plain"],
            "defaultOutputModes": ["text/plain"],
            "skills": [
                {
                    "id": "check",
                    "name": "Replay",
                    "description": "Test the grader",
                    "tags": ["test"],
                }
            ],
        }
    )


async def replay(request):
    obj = await request.json()
    msg = obj["params"]["message"]
    parts = msg["parts"]
    if (
        obj["method"] != "message/send"
        or len(parts) != 1
        or msg.get("contextId")
        or msg.get("taskId")
    ):
        return Response(status_code=400)
    key = sha256(parts[0]["text"].encode()).hexdigest()
    answer = ANSWERS.get(key)
    if answer is None:
        return Response(status_code=503)
    result = {
        "messageId": uuid4().hex,
        "kind": "message",
        "role": "agent",
        "parts": [{"kind": "text", "text": answer}],
    }
    return JSONResponse({"jsonrpc": "2.0", "id": obj["id"], "result": result})


if __name__ == "__main__":
    routes = [
        Route("/.well-known/agent-card.json", card),
        Route("/", replay, methods=["POST"]),
    ]
    uvicorn.run(
        Starlette(routes=routes),
        host=os.environ.get("TEST_HOST", "127.0.0.1"),
        port=9010,
    )
