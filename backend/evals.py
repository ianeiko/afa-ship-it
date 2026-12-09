"""Freeze a traced run into a LangSmith dataset, then score the prompt on it.

    uv run python evals.py save <run URL>      # one example per run
    uv run python evals.py score <label> [n]   # n runs per example (default 3)

An example holds the run's request, its day and every tool output, so a
replay reads the same issue on any day. Scoring calls the real model (it
costs money) with backend/prompts/digest.md and the code checks in
checks.py. Each run's digest lands in ../.verify/evals/<label>/<date>.md.
"""

import asyncio
import datetime as dt
import json
import re
import sys
from pathlib import Path

from langchain.agents.middleware import wrap_tool_call
from langchain_core.messages import ToolMessage
from langsmith import Client

import checks
from digest import build_digester

DATASET = "afa-ship-it-digest-frozen"
OUT = Path(__file__).parent.parent / ".verify" / "evals"


class NoIssues:
    """A source with nothing in it: a tool call the run never made finds no issue."""

    def dates(self) -> list[str]:
        return []

    def issue(self, date: str) -> tuple[None, str]:
        return None, "not in the frozen run"


def _key(name: str, args: dict) -> str:
    return f"{name} {json.dumps(args, sort_keys=True)}"


def replay(tools: list[dict]):
    """Answer each tool call the run made with its saved output."""
    saved = {_key(t["name"], t["args"]): t["output"] for t in tools}

    @wrap_tool_call
    def frozen(request, handler):
        call = request.tool_call
        output = saved.get(_key(call["name"], call["args"]))
        if output is None:  # a call the run never made: the real tool, no issues
            return handler(request)
        return ToolMessage(output, tool_call_id=call["id"], name=call["name"])

    return frozen


async def _trace(client: Client, url: str) -> list:
    project = re.search(r"/p/([0-9a-f-]{36})", url)[1]
    trace = re.search(r"(?:trace_id=|/r/)([0-9a-f-]{36})", url)[1]
    fields = ["ID", "NAME", "RUN_TYPE", "INPUTS", "OUTPUTS", "START_TIME", "IS_ROOT"]
    runs = client.runs.query(project_ids=[project], trace_id=trace, selects=fields)
    return sorted([r async for r in runs], key=lambda r: r.start_time)


def save(url: str) -> None:
    client = Client()
    runs = asyncio.run(_trace(client, url))
    root = next(r for r in runs if r.is_root)
    tools = [
        {"name": r.name, "args": r.inputs, "output": r.outputs["output"]["content"]}
        for r in runs
        if r.run_type == "tool"
    ]
    if client.has_dataset(dataset_name=DATASET):
        dataset = client.read_dataset(dataset_name=DATASET)
    else:
        dataset = client.create_dataset(DATASET, description="Digest tool outputs")
    if any(client.list_examples(dataset_name=DATASET, metadata={"run_url": url})):
        sys.exit(f"Already in {DATASET}: {url}")
    client.create_example(
        dataset_name=DATASET,
        inputs={
            "request": root.inputs["messages"][-1]["content"],
            "day": root.start_time.date().isoformat(),
            "tools": tools,
        },
        reference_outputs={"digest": root.outputs["messages"][-1]["content"]},
        metadata={"run_url": url},
    )
    print(f"Saved {len(tools)} tool outputs to {DATASET}: {dataset.url}")


def _digest(inputs: dict) -> dict:
    digester = build_digester(
        source=NoIssues(),
        today=dt.date.fromisoformat(inputs["day"]),
        middleware=[replay(inputs["tools"])],
    )
    return {"digest": digester(inputs["request"])["digest"]}


def _evaluator(check):
    def evaluate(inputs: dict, outputs: dict) -> dict:
        tools = "\n".join(t["output"] for t in inputs["tools"])
        why = check(outputs["digest"], tools)
        return {"key": check.__name__, "score": int(not why), "comment": why}

    return evaluate


def score(label: str, repetitions: int) -> None:
    results = Client().evaluate(
        _digest,
        data=DATASET,
        evaluators=[_evaluator(c) for c in checks.CHECKS],
        experiment_prefix=f"digest-{label}",
        num_repetitions=repetitions,
    )
    passed = {c.__name__: [0, 0] for c in checks.CHECKS}
    for row in results:
        dates = [t["args"].get("date") for t in row["example"].inputs["tools"]]
        folder = OUT / label
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{next(filter(None, dates), 'none')}.md").write_text(
            row["run"].outputs["digest"]
        )
        for result in row["evaluation_results"]["results"]:
            passed[result.key][0] += result.score
            passed[result.key][1] += 1
    total = [sum(p[i] for p in passed.values()) for i in (0, 1)]
    print(f"{label}: {results.experiment_name}")
    for name, (ok, n) in passed.items():
        print(f"  {name:22} {ok}/{n}")
    print(f"  {'total':22} {total[0]}/{total[1]}")


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["save", url]:
            save(url)
        case ["score", label, *n]:
            score(label, int(n[0]) if n else 3)
        case _:
            sys.exit(__doc__)
