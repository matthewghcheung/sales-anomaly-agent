"""The agent loop: Claude decides which tool to call next, sees the result, and repeats
until it has enough evidence to write the manager brief."""
import json

from agent.tools import TOOL_SPECS, TOOLS

MODEL = "claude-haiku-5-5"
MAX_STEPS = 12

SYSTEM = """You are a sales analytics agent for a beverage company in Thailand.
Every week you investigate the latest week's sales and brief the commercial leadership team.

How to work:
1. Start with the overview, then find anomalies.
2. For each material anomaly, drill down to locate it, check drivers (promotion, distribution),
   and search market notes for an explanation.
3. Separate what the data confirms from what is a hypothesis.

Then write the brief (under 250 words) with these sections:
- Headline: one sentence on the week.
- Top issues: for each, what happened (THB and %), where, the likely cause with evidence,
  and confidence (high / medium / low).
- Actions: one concrete action and owner (e.g. Supply chain, Trade marketing, E-commerce) per issue.
Never invent numbers; use only tool results."""


def run_agent(client, model: str = MODEL, on_step=None):
    """Run the loop. Returns (brief_text, trace). `on_step` is called with each trace entry."""
    messages = [{"role": "user", "content": "Run this week's sales check and write the brief."}]
    trace = []
    for _ in range(MAX_STEPS):
        resp = client.messages.create(model=model, max_tokens=1500, system=SYSTEM,
                                      tools=TOOL_SPECS, messages=messages)
        messages.append({"role": "assistant", "content": resp.content})
        if resp.stop_reason != "tool_use":
            return "".join(b.text for b in resp.content if b.type == "text"), trace
        results = []
        for block in resp.content:
            if block.type != "tool_use":
                continue
            try:
                output = TOOLS[block.name](**block.input)
            except Exception as e:  # report bad tool calls back to the model
                output = {"error": str(e)}
            step = {"tool": block.name, "input": block.input, "output": output}
            trace.append(step)
            if on_step:
                on_step(step)
            results.append({"type": "tool_result", "tool_use_id": block.id,
                            "content": json.dumps(output, default=str)})
        messages.append({"role": "user", "content": results})
    return "Stopped: reached the step limit before finishing the brief.", trace
