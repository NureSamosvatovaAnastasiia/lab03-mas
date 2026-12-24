
import csv
import json
import random
import shutil
from pathlib import Path

HERE = Path(__file__).parent


def main() -> None:
    reports = sorted((HERE / "reports").glob("*.md"))
    if not reports:
        raise SystemExit("Спочатку запустіть: uv run python -m eval.run_experiment")
    if (HERE / "scores.csv").exists():
        raise SystemExit("eval/scores.csv вже є; видаліть його, щоб перемішати заново.")
    requests = {r["id"]: r["request"]
                for r in json.loads((HERE / "requests.json").read_text(encoding="utf-8"))}
    random.shuffle(reports)
    blind = HERE / "blind"
    shutil.rmtree(blind, ignore_errors=True)
    blind.mkdir()
    key = []
    for number, path in enumerate(reports, 1):
        code = f"A{number:02}"
        request_id, system = path.stem.split("_")
        body = path.read_text(encoding="utf-8").split("\n## Рішення")[0]
        (blind / f"{code}.md").write_text(
            f"Журнал:\n```\n{requests[request_id]}\n```\n\n{body}\n", encoding="utf-8")
        key.append([code, request_id, system])
    with open(HERE / "key.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([["code", "id", "system"], *key])
    with open(HERE / "scores.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([["code", "score_0_2", "comment"],
                                 *[[row[0], "", ""] for row in key]])
    print(f"Перемішано {len(key)} файлів у eval/blind")


if __name__ == "__main__":
    main()
