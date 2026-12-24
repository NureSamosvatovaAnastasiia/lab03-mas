
from google.adk import Agent
from google.adk.models.base_llm import BaseLlm
from pydantic import BaseModel

from .agents import LANGUAGE, UNTRUSTED
from .schemas import Impact, Postmortem, RootCause, Timeline


class SoloResult(BaseModel):
    timeline: Timeline
    root_cause: RootCause
    impact: Impact
    postmortem: Postmortem


def build_solo_agent(model: BaseLlm | str) -> Agent:
    return Agent(
        name="solo",
        model=model,
        instruction=f"""
You analyse an incident log alone. For the log in the user message:
1) build a timeline of 3-15 events in ascending time order, timestamps copied exactly;
2) state the root cause, 0-4 contributing factors, 1-5 pieces of evidence, confidence;
3) set severity SEV1-SEV4, affected services, user impact, 0-3 detection gaps;
4) write a blameless postmortem: title, summary, 1-4 lessons and 2-6 action items,
   each with a concrete owner, deadline and priority P1-P3.
{UNTRUSTED}
{LANGUAGE}
""",
        output_schema=SoloResult,
        output_key="solo",
    )
