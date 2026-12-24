
import asyncio
import csv
import json
from pathlib import Path

from run_cli import make_model, run_once

HERE = Path(__file__).parent


async def compare(systems: dict, requests: list[dict], pause: float = 20.0) -> list[dict]:
    rows = []
    for item in requests:
        for repeat in (1, 2, 3):
            for name, agent in systems.items():
                row = {"id": item["id"], "repeat": repeat, "system": name}
                try:
                    result = await run_once(agent, item["request"])
                    row |= {"agents": " ".join(sorted(result["llm_calls"])),
                            "llm_calls": sum(result["llm_calls"].values()),
                            "tokens": sum(result["tokens"].values()),
                            "seconds": result["seconds"], "error": ""}
                except Exception as error:
                    row["error"] = repr(error)[:200]
                rows.append(row)
                print(row)
                await asyncio.sleep(pause)
    return rows


def main() -> None:
    model = make_model()
    from app.agent import build_workflow
    from app.coordinator import build_coordinator

    requests = json.loads((HERE / "requests.json").read_text(encoding="utf-8"))[:3]
    systems = {"graph": build_workflow(model), "coordinator": build_coordinator(model)}
    rows = asyncio.run(compare(systems, requests))
    with open(HERE / "coordinator.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "repeat", "system", "agents",
                                               "llm_calls", "tokens", "seconds", "error"])
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
