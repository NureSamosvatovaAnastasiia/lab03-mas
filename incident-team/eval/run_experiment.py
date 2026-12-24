
import asyncio
import csv
import json
from pathlib import Path

from app.checks import action_issues, timeline_issues
from app.nodes import render_report
from run_cli import make_model, run_once

HERE = Path(__file__).parent
FIELDS = ["id", "system", "events", "timeline_issues", "actions", "action_issues",
          "evidence", "factors", "gaps", "drafts", "stop_reason", "llm_calls",
          "tokens", "seconds", "error"]


def metrics(state: dict, log: str, result: dict) -> dict:
    """Детерміновані ознаки якості результату і вартість."""
    timeline = state.get("timeline") or {}
    cause = state.get("root_cause") or {}
    impact = state.get("impact") or {}
    pm = state.get("postmortem") or {}
    return {
        "events": len(timeline.get("events", [])),
        "timeline_issues": len(timeline_issues(timeline, log)),
        "actions": len(pm.get("actions", [])),
        "action_issues": len(action_issues(pm)),
        "evidence": len(cause.get("evidence", [])),
        "factors": len(cause.get("contributing_factors", [])),
        "gaps": len(impact.get("detection_gaps", [])),
        "drafts": state.get("drafts", 1),
        "stop_reason": state.get("stop_reason", "single call"),
        "llm_calls": sum(result["llm_calls"].values()),
        "tokens": sum(result["tokens"].values()),
        "seconds": result["seconds"],
    }


async def experiment(team, solo, requests: list[dict], pause: float = 20.0,
                     reports: Path | None = None) -> list[dict]:
    rows = []
    for item in requests:
        for system, agent in (("team", team), ("solo", solo)):
            try:
                result = await run_once(agent, item["request"])
                state = result["state"]
                if system == "solo":
                    state = state.get("solo") or {}
                if not state.get("postmortem"):
                    raise RuntimeError("система не повернула постмортем")
                rows.append({"id": item["id"], "system": system,
                             **metrics(state, item["request"], result), "error": ""})
                if reports:
                    name = f"{item['id']}_{system}"
                    (reports / f"{name}.md").write_text(render_report(state), encoding="utf-8")
                    (reports / f"{name}_trace.json").write_text(
                        json.dumps(result, ensure_ascii=False, indent=2, default=str),
                        encoding="utf-8")
            except Exception as error:  
                rows.append({"id": item["id"], "system": system, "error": repr(error)[:200]})
            print(rows[-1])
            await asyncio.sleep(pause)   
    return rows


def main() -> None:
    model = make_model()
    from app.agent import build_workflow
    from app.baseline import build_solo_agent

    requests = json.loads((HERE / "requests.json").read_text(encoding="utf-8"))
    (HERE / "reports").mkdir(exist_ok=True)
    rows = asyncio.run(experiment(build_workflow(model), build_solo_agent(model),
                                  requests, reports=HERE / "reports"))
    with open(HERE / "results.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
