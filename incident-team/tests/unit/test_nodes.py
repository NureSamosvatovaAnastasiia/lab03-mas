
from app.checks import action_issues, redact, time_key, timeline_issues
from app.nodes import render_report
from tests.fixtures import (ACTION, CAUSE, IMPACT, LOG, NO_OWNER, POSTMORTEM,
                            TIMELINE, UNSORTED)


def test_time_key():
    assert time_key("2026-12-20T14:05") == ("2026-12-20", 14, 5, 0)
    assert time_key("25:00") is None


def test_timeline_issues():
    assert timeline_issues(TIMELINE, LOG) == []
    assert any("впорядковані" in i for i in timeline_issues(UNSORTED, LOG))
    assert any("немає в журналі" in i
               for i in timeline_issues({"events": [{"time": "09:00"}] * 3}, LOG))


def test_action_issues():
    assert action_issues(POSTMORTEM) == []
    assert any("відповідального" in i for i in action_issues(NO_OWNER))
    assert action_issues({"actions": []})
    assert any("термін" in i for i in action_issues({"actions": [ACTION, {**ACTION, "due": ""}]}))


def test_redact():
    assert "qwerty" not in redact("14:00 db password=qwerty failed")


def test_render_report():
    text = render_report({"timeline": TIMELINE, "root_cause": CAUSE, "impact": IMPACT,
                          "postmortem": POSTMORTEM})
    assert "SEV2" in text and "| P1 |" in text and "## Рішення" not in text
