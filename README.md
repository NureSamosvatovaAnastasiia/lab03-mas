# lab03-mas: аналіз журналу інциденту (варіант 12)

Мультиагентна система на Google ADK 2.x. Вхід: журнал інциденту. Вихід: постмортем
із хронологією, першопричиною, впливом і діями з відповідальними.

```bash
uv run pytest -q tests/unit                          # тести без ключа
uv run python run_cli.py --file examples/incident1.log
uv run python -m eval.run_experiment                 # експеримент
agents-cli playground
```

Документи: [REPORT.md](REPORT.md), [MAS-CARD.md](MAS-CARD.md).
