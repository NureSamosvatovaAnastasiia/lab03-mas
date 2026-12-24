import csv
from pathlib import Path
from statistics import mean

HERE = Path(__file__).parent
NUMERIC = ["quality", "events", "timeline_issues", "actions", "action_issues",
           "evidence", "gaps", "llm_calls", "tokens", "seconds"]


def read(name: str) -> list[dict]:
    with open(HERE / name, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def table(header: list[str], rows: list[list]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(v) for v in row) + " |" for row in rows]
    return "\n".join(lines)


def main() -> None:
    results = read("results.csv")
    key = {r["code"]: (r["id"], r["system"]) for r in read("key.csv")}
    scores = {key[r["code"]]: r["score_0_2"].strip() for r in read("scores.csv")}
    for row in results:
        row["quality"] = scores.get((row["id"], row["system"]), "")
    ok = [r for r in results if not r["error"]]
    missing = [f"{r['id']}/{r['system']}" for r in ok if r["quality"] not in {"0", "1", "2"}]
    if missing:
        raise SystemExit(f"Немає оцінки 0, 1 або 2 для: {', '.join(missing)}")

    columns = ["id", "system", *NUMERIC]
    detail = table(columns, [[r[c] for c in columns] for r in ok])
    means = []
    for metric in NUMERIC:
        values = [[float(r[metric]) for r in ok if r["system"] == s] for s in ("team", "solo")]
        means.append([metric, *[round(mean(v), 2) if v else "-" for v in values]])
    text = detail + "\n\nСередні значення:\n\n" + table(["метрика", "team", "solo"], means)
    errors = [f"- {r['id']}/{r['system']}: {r['error']}" for r in results if r["error"]]
    if errors:
        text += "\n\nНевдалі запуски:\n" + "\n".join(errors)
    (HERE / "summary.md").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
