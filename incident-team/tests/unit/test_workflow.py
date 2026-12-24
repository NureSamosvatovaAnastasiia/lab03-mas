
import asyncio

from app.agent import build_workflow
from app.nodes import MAX_DRAFTS, MAX_TIMELINE_ATTEMPTS
from run_cli import run_once
from tests.fixtures import (IM, LOG, NO_OWNER, POSTMORTEM, PW, RC, REVISE, RV,
                            APPROVE, TIMELINE, TL, UNSORTED, script)
from tests.scripted import ScriptedLlm


def run(scenario, request=LOG):
    model = ScriptedLlm(model="scripted", script=scenario, calls=[], instructions=[])
    return asyncio.run(run_once(build_workflow(model), request)), model


def test_happy_path():
    result, model = run(script())
    state = result["state"]
    assert state["stop_reason"] == "approved" and state["drafts"] == 1
    assert "## Хронологія" in state["report"] and "backend team" in state["report"]
    assert sorted(model.calls) == sorted([TL, RC, IM, PW, RV])
    assert sum(result["llm_calls"].values()) == 5


def test_revise_loop_then_approve():
    result, model = run(script(reviewer=[REVISE, APPROVE]))
    assert result["state"]["drafts"] == 2
    assert model.calls.count(PW) == 2 and model.calls.count(RC) == 1
    second = [i for i in model.instructions if PW in i][1]
    assert "додай дію про canary" in second       # зауваження дійшло до автора


def test_loop_is_bounded():
    result, model = run(script(reviewer=[REVISE]))
    assert result["state"]["stop_reason"] == "max_drafts"
    assert model.calls.count(PW) == MAX_DRAFTS == model.calls.count(RV)


def test_action_without_owner_returns_to_writer_before_reviewer():
    result, model = run(script(writer=[NO_OWNER, POSTMORTEM]))
    assert model.calls[-3:] == [PW, PW, RV]
    assert result["state"]["stop_reason"] == "approved"


def test_reviewer_cannot_approve_actions_without_owner():
    result, _ = run(script(writer=[NO_OWNER]))
    assert result["state"]["stop_reason"] == "max_drafts"
    assert result["state"]["action_issues"]


def test_unsorted_timeline_returns_to_builder():
    result, model = run(script(timeline=[UNSORTED, TIMELINE]))
    assert model.calls[:2] == [TL, TL]
    assert result["state"]["timeline"] == TIMELINE


def test_timeline_is_repaired_on_last_attempt():
    result, model = run(script(timeline=[UNSORTED]))
    assert model.calls.count(TL) == MAX_TIMELINE_ATTEMPTS
    assert result["state"]["timeline"] == TIMELINE
    assert result["state"]["timeline_raw_issues"]


def test_invented_timeline_aborts():
    fake = {"events": [{"time": "03:00", "source": "x", "description": "y"}] * 3}
    result, model = run(script(timeline=[fake]))
    assert model.calls == [TL, TL]
    assert any("Запит відхилено" in s["text"] for s in result["trace"])


def test_bad_requests_are_rejected_without_llm():
    for request in ("сервер впав", "Сервер упав учора ввечері, подивіться будь ласка, що це."):
        result, model = run({}, request)
        assert model.calls == []
        assert any("Запит відхилено" in s["text"] for s in result["trace"])
