
import asyncio

from app.agent import build_workflow
from app.baseline import build_solo_agent
from eval.run_experiment import experiment
from tests.fixtures import CAUSE, IMPACT, LOG, POSTMORTEM, TIMELINE, script
from tests.scripted import ScriptedLlm


def test_experiment_rows():
    solo = {"timeline": TIMELINE, "root_cause": CAUSE, "impact": IMPACT,
            "postmortem": POSTMORTEM}
    team_model = ScriptedLlm(model="s", script=script(), calls=[], instructions=[])
    solo_model = ScriptedLlm(model="s", script={"alone": [solo]}, calls=[], instructions=[])
    rows = asyncio.run(experiment(build_workflow(team_model), build_solo_agent(solo_model),
                                  [{"id": "T", "request": LOG}], pause=0))
    assert [r["llm_calls"] for r in rows] == [5, 1]
    assert all(r["timeline_issues"] == 0 and r["action_issues"] == 0 for r in rows)
