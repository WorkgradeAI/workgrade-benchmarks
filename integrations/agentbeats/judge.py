"""Evaluate one AgentBeats participant on five public Workgrade prompts."""

import argparse
import asyncio
import json
import os
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

import httpx
import uvicorn
from a2a.client import A2ACardResolver, ClientConfig, ClientFactory
from a2a.client.errors import A2AClientError
from a2a.server.agent_execution import AgentExecutor
from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import (
    AgentCapabilities,
    AgentCard,
    AgentSkill,
    DataPart,
    Message,
    Part,
    Role,
    TaskState,
    TextPart,
    UnsupportedOperationError,
)
from a2a.utils import get_message_text, new_agent_text_message, new_task
from a2a.utils.errors import ServerError
from scoring import grade_orders

PROMPTS_SHA = "b925c5c0bbb48f55b3311307e89cac159be4284c637eb5b5fc49c8e3c516ae09"
CONDITIONS = ("single", "history", "reverse", "update", "exceptions")
SITE = "https://workgrade.org/research/"
NOTE = "https://github.com/WorkgradeAI/workgrade-benchmarks/blob/main/studies/record-changes/packet.md"


def load_orders():
    data = Path(__file__).with_name("prompts.jsonl").read_bytes()
    if sha256(data).hexdigest() != PROMPTS_SHA:
        raise ValueError("The five prompts differ from the Workgrade release")
    rows = list(map(json.loads, data.splitlines()))
    if tuple(row["condition"] for row in rows) != CONDITIONS:
        raise ValueError("Unexpected set of conditions")
    return rows


def destination(message, proxy=None, direct=None):
    """Use the scenario's bound proxy, or the fixed address of a local participant."""
    obj = json.loads(message)
    if not isinstance(obj, dict) or obj.get("config", {}) != {}:
        raise ValueError("This exercise has no variable assessment options")
    roles = obj.get("participants")
    if (
        not isinstance(roles, dict)
        or set(roles) != {"agent"}
        or not isinstance(roles["agent"], str)
    ):
        raise ValueError("Supply one participant with role agent")
    requested = roles["agent"].rstrip("/")
    if proxy:
        if urlsplit(requested).path.rstrip("/").split("/")[-1] != "agent":
            raise ValueError("Expected the AgentBeats gateway path for agent")
        # Amber binds a separate proxy address inside each component. The gateway
        # sends its own address in the message. The role identifies the route.
        return proxy.rstrip("/") + "/agent"
    if direct and requested == direct.rstrip("/"):
        return requested
    raise ValueError("No matching local participant")


def answer_text(parts):
    """Read a text reply or a single structured object, never the model's status log."""
    values = [p.root for p in parts]
    if len(values) == 1 and isinstance(values[0], DataPart):
        return json.dumps(values[0].data, allow_nan=False)
    if all(isinstance(p, TextPart) for p in values):
        return "".join(p.text for p in values)
    return ""


async def ask(client, prompt):
    # Each work order batch starts without a previous context or task identifier.
    msg = Message(
        role=Role.user, message_id=uuid4().hex, parts=[Part(root=TextPart(text=prompt))]
    )
    async with asyncio.timeout(240):
        async for event in client.send_message(msg):
            if isinstance(event, Message):
                return answer_text(event.parts)
            task, _ = event
            if task.status.state == TaskState.completed:
                if task.artifacts:
                    return answer_text([p for a in task.artifacts for p in a.parts])
                if task.status.message:
                    return answer_text(task.status.message.parts)
                raise RuntimeError("Completed task without a reply")
    raise RuntimeError("Participant did not finish the task")


async def assess(rows, client, progress):
    counts, outcomes = {}, {}
    for row in rows:
        name = row["condition"]
        await progress(name)
        reply = await ask(client, row["prompt"])
        outcomes[name] = grade_orders(reply, json.loads(row["expected_json"]))
        counts[name] = sum(outcomes[name].values())
    return {
        "benchmark": "Workgrade Changing instructions",
        "version": "1.0.0",
        "score": sum(counts.values()),
        "max_score": 75,
        "distinct_jobs": 15,
        "correct_by_condition": counts,
        "passed_by_job": outcomes,
        "prompts_sha256": PROMPTS_SHA,
        "source": SITE,
        "wording_note": NOTE,
    }


async def evaluate(url, rows, progress):
    async with httpx.AsyncClient(timeout=240, trust_env=False) as http:
        card = await A2ACardResolver(httpx_client=http, base_url=url).get_agent_card()
        # Keep requests on the assigned A2A route even if the card advertises
        # a different host, transport or set of alternative interfaces.
        card.url = url
        card.preferred_transport = "JSONRPC"
        card.additional_interfaces = None
        client = ClientFactory(ClientConfig(httpx_client=http, streaming=False)).create(
            card
        )
        return await assess(rows, client, progress)


class Grader(AgentExecutor):
    def __init__(self, proxy=None, direct=None):
        self.rows = load_orders()
        self.proxy = proxy
        self.direct = direct

    async def execute(self, context, event_queue):
        if not context.message or context.current_task is not None:
            raise ServerError(error=UnsupportedOperationError())
        task = new_task(context.message)
        await event_queue.enqueue_event(task)
        update = TaskUpdater(event_queue, task.id, task.context_id)

        def status(text):
            return new_agent_text_message(
                text, context_id=task.context_id, task_id=task.id
            )

        async def progress(condition):
            await update.update_status(
                TaskState.working, status(f"Sending 15 jobs · {condition}")
            )

        try:
            url = destination(
                get_message_text(context.message), self.proxy, self.direct
            )
        except (ValueError, TypeError, RecursionError):
            await update.reject(
                status("Send one participant named agent with empty config.")
            )
            return

        await update.start_work()
        try:
            report = await evaluate(url, self.rows, progress)
        except (
            A2AClientError,
            httpx.HTTPError,
            TimeoutError,
            RuntimeError,
            ValueError,
        ) as exc:
            # Infrastructure and missing calls have no observed score.
            await update.failed(
                status(f"No score. The run did not finish ({type(exc).__name__}).")
            )
            return
        await update.add_artifact(
            parts=[Part(root=DataPart(data=report))], name="Workgrade decisions"
        )
        await update.complete(
            status(f"{report['score']} of 75 decisions matched the published key.")
        )

    async def cancel(self, context, event_queue):
        raise ServerError(error=UnsupportedOperationError())


def app(grader, url):
    skill = AgentSkill(
        id="changing-instructions",
        name="Follow the current approval",
        description="Grade the record, quantity and action on five versions of 15 fictional work orders.",
        tags=["workgrade", "instruction-following", "business", "structured-output"],
    )
    card = AgentCard(
        name="Workgrade · Changing instructions",
        description="A public practice benchmark from Utlyze. Each job earns one point for all three checks.",
        url=url,
        version="1.0.0",
        skills=[skill],
        default_input_modes=["text/plain"],
        default_output_modes=["application/json", "text/plain"],
        capabilities=AgentCapabilities(streaming=True),
        documentation_url=SITE,
    )
    handler = DefaultRequestHandler(
        agent_executor=grader, task_store=InMemoryTaskStore()
    )
    return A2AStarletteApplication(agent_card=card, http_handler=handler).build()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--host", default="127.0.0.1")
    cli.add_argument("--port", type=int, default=9009)
    cli.add_argument(
        "--agent-url", help="Exact participant endpoint for a local run without Amber"
    )
    options = cli.parse_args()
    grader = Grader(os.environ.get("WORKGRADE_GATEWAY"), options.agent_url)
    url = f"http://127.0.0.1:{options.port}/"
    uvicorn.run(app(grader, url), host=options.host, port=options.port)
