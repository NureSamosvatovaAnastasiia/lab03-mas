
import argparse
import asyncio
import json
import time
from collections import defaultdict
from pathlib import Path

from google.adk import Workflow
from google.adk.runners import InMemoryRunner
from google.genai import types

APP_NAME = "incident_team"


async def run_once(agent, request: str) -> dict:
    """Виконує агента або граф один раз і повертає стан, трасування і метрики."""
    runner = InMemoryRunner(agent=agent, app_name=APP_NAME)
    session = await runner.session_service.create_session(app_name=APP_NAME, user_id="student")
    trace, calls, tokens = [], defaultdict(int), defaultdict(int)
    started = time.perf_counter()
    message = types.Content(role="user", parts=[types.Part(text=request)])
    async for event in runner.run_async(user_id="student", session_id=session.id,
                                        new_message=message):
        text = ""
        if event.content and event.content.parts:
            text = "".join(p.text or "" for p in event.content.parts)
        route = event.actions.route if event.actions else None
        # Події вузлів-функцій мають автором сам граф; це не виклики LLM
        from_model = event.content and event.author != "user" and \
            event.content.role == "model" and not (
                isinstance(agent, Workflow) and event.author == agent.name)
        if event.usage_metadata or from_model:
            calls[event.author] += 1
        if event.usage_metadata:
            tokens[event.author] += event.usage_metadata.total_token_count or 0
        node = (event.node_info.path or "") if event.node_info else ""
        trace.append({"t": round(time.perf_counter() - started, 2), "author": event.author,
                      "node": node.split("/")[-1], "route": route, "text": text[:400]})
    session = await runner.session_service.get_session(
        app_name=APP_NAME, user_id="student", session_id=session.id)
    return {"state": dict(session.state), "trace": trace, "llm_calls": dict(calls),
            "tokens": dict(tokens), "seconds": round(time.perf_counter() - started, 2)}


def format_trace(trace: list[dict]) -> str:
    rows = [f"{'t, с':>7}  {'author':<20} {'node':<24} route"]
    rows += [f"{s['t']:>7}  {s['author']:<20} {s['node']:<24} {s['route'] or '-'}"
             for s in trace]
    return "\n".join(rows)


def make_model():
    from dotenv import load_dotenv
    load_dotenv(".env")
    load_dotenv("app/.env")
    from google.adk.models import Gemini

    from app.agent import MODEL
    return Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("request", nargs="?", help="текст журналу")
    parser.add_argument("--file", help="файл із журналом")
    parser.add_argument("--mode", choices=["team", "solo", "coordinator"], default="team")
    args = parser.parse_args()
    if not args.file and not args.request:
        parser.error("вкажіть текст журналу або --file")
    request = Path(args.file).read_text(encoding="utf-8") if args.file else args.request

    model = make_model()
    from app.agent import build_workflow
    from app.baseline import build_solo_agent
    from app.coordinator import build_coordinator
    from app.nodes import render_report

    agent = {"team": build_workflow, "solo": build_solo_agent,
             "coordinator": build_coordinator}[args.mode](model)
    result = asyncio.run(run_once(agent, request))

    state = result["state"]
    if args.mode == "coordinator":
        report = result["trace"][-1]["text"]
    elif args.mode == "solo":
        report = render_report(state.get("solo") or {})
    else:
        report = state.get("report") or (result["trace"][-1]["text"])
    summary = (f"[{args.mode}] LLM calls: {result['llm_calls']}, "
               f"tokens: {sum(result['tokens'].values())}, time: {result['seconds']} s")
    print(report, "\n", format_trace(result["trace"]), "\n", summary, sep="\n")

    out = Path("runs") / time.strftime("%Y%m%d_%H%M%S")
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{args.mode}_report.md").write_text(report, encoding="utf-8")
    (out / f"{args.mode}_trace.txt").write_text(
        format_trace(result["trace"]) + "\n" + summary + "\n", encoding="utf-8")
    (out / f"{args.mode}_trace.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(f"saved: {out}")


if __name__ == "__main__":
    main()
