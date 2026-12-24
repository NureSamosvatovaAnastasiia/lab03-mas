
LOG = """2026-12-20 14:00 deploy: release v2.3 started
2026-12-20 14:05 api: ERROR connection pool exhausted
2026-12-20 14:07 monitoring: alert 5xx rate 40%
2026-12-20 14:20 on-call: rollback to v2.2
2026-12-20 14:25 api: error rate back to normal"""

TIMELINE = {"events": [
    {"time": "2026-12-20 14:00", "source": "deploy", "description": "старт релізу"},
    {"time": "2026-12-20 14:05", "source": "api", "description": "пул вичерпано"},
    {"time": "2026-12-20 14:20", "source": "on-call", "description": "відкат"},
]}
UNSORTED = {"events": list(reversed(TIMELINE["events"]))}
CAUSE = {"root_cause": "витік з'єднань у v2.3", "contributing_factors": [],
         "evidence": ["14:05 пул вичерпано"], "confidence": "medium"}
IMPACT = {"severity": "SEV2", "affected_services": ["api"],
          "user_impact": "помилки 5xx 20 хв", "detection_gaps": []}
ACTION = {"action": "додати тест пулу", "owner": "backend team", "due": "7 днів",
          "priority": "P1"}
POSTMORTEM = {"title": "Вичерпання пулу", "summary": "Реліз спричинив помилки.",
              "lessons": ["потрібен canary"],
              "actions": [ACTION, {**ACTION, "action": "алерт на пул", "priority": "P2"}]}
NO_OWNER = {**POSTMORTEM, "actions": [{**ACTION, "owner": "TBD"}, ACTION]}
APPROVE = {"decision": "APPROVE", "comments": []}
REVISE = {"decision": "REVISE", "comments": ["додай дію про canary"]}

TL, RC, IM = "SRE timeline engineer", "root cause analyst", "impact analyst"
PW, RV = "postmortem writer", "incident review lead"


def script(**override) -> dict:
    base = {"timeline": [TIMELINE], "cause": [CAUSE], "impact": [IMPACT],
            "writer": [POSTMORTEM], "reviewer": [APPROVE]}
    base.update(override)
    return {TL: list(base["timeline"]), RC: list(base["cause"]), IM: list(base["impact"]),
            PW: list(base["writer"]), RV: list(base["reviewer"])}
