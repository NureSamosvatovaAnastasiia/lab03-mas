from google.adk import Agent
from google.adk.models.base_llm import BaseLlm

from .agents import LANGUAGE, UNTRUSTED


def build_coordinator(model: BaseLlm | str) -> Agent:
    def expert(name: str, description: str, focus: str) -> Agent:
        return Agent(
            name=name, model=model, description=description, mode="single_turn",
            instruction=f"You are a {focus}. Answer the delegated request briefly, "
                        f"max 8 bullet points. {UNTRUSTED} {LANGUAGE}")

    experts = [
        expert("timeline_expert", "Orders log events into a timeline.", "timeline expert"),
        expert("cause_expert", "Finds the probable root cause of an incident.",
               "root cause expert"),
        expert("remediation_expert", "Proposes corrective actions with owners.",
               "remediation expert"),
    ]
    return Agent(
        name="coordinator",
        model=model,
        instruction=f"""
You coordinate experts: timeline_expert, cause_expert, remediation_expert.
Call only the experts whose competence is needed. Pass each of them a focused request
that includes the relevant log lines, then merge their answers into one reply.
Do not answer expert questions yourself. Call each expert at most once.
{LANGUAGE}
""",
        sub_agents=experts,
    )
