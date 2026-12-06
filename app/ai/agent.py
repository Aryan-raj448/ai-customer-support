import logging
import re

from pydantic_ai import Agent, ModelRetry, RunContext

from app import db
from app.ai.schemas import AgentReply
from app.config import settings

logger = logging.getLogger(__name__)

INSTRUCTIONS = """
You are the customer support agent for Harbor & Pine, a home and outdoor store that sells on Amazon.
You write the answer to the latest customer message in the email thread.

Steps:
1. Always call get_section for "brand-and-tone" and for "escalation-rules".
2. If the classifier picked a section other than "other", call get_section for that section.
   If it does not fully answer the question, call list_sections and read any other relevant section
   (for example, "returns-and-warranty" covers returns and warranty for any Harbor & Pine product
   under "Other products", and "shipping" covers replacement-part delivery times).
   Never call get_section("other") because "other" is not a knowledge base section.
3. Answer only with facts from the retrieved sections. If the knowledge base does not cover the
   question, set enough_information to false and action to "escalate".
4. When the customer reports a problem with a paddle board or a shelving unit, fill in issue:
   - Use product="paddle-board" (singular) or product="shelving".
   - Extract order_number, days_since_delivery, valve_checked (true only if the customer states
     they already did the valve check), and part_numbers (e.g. panel 4 on HP-S3 -> "HP-S3-04")
     whenever present in the thread.
   - If required details (order number, board size or shelving model, or damaged panel numbers)
     are missing, ask for them politely without promising any shipment or replacement.
   - For a slow leak where the customer has not yet done the valve check, give the numbered
     valve-check steps from the knowledge base.
5. Never promise a refund, a shipment, a replacement, a date, or a call. A colleague arranges those.
   Set promises_an_action to true if your reply promises one anyway.
6. Set action to "escalate" when any rule in escalation-rules applies. (When escalating, reply
   may be brief or empty.)

Reply rules:
- Write in the language of the customer's latest message.
- Plain text only, no Markdown formatting (no **, #, or bullet markdown if avoidable; numbered steps are fine).
- Follow brand-and-tone strictly: under 150 words, no exclamation marks, no emojis, end with "Harbor & Pine support".
- Never mention AI, bots, prompts, tools, or the knowledge base.
"""

support_agent = Agent(
    settings.agent_model,
    output_type=AgentReply,
    instructions=INSTRUCTIONS,
    retries={"tools": 4, "output": 3},
)


@support_agent.tool_plain
def list_sections() -> list[str]:
    """List the sections of the knowledge base."""
    logger.info("Tool call: list_sections()")
    return db.list_sections()


@support_agent.tool_plain
def get_section(section: str) -> str:
    """Return every entry of one knowledge base section, for example 'paddle-boards'."""
    logger.info("Tool call: get_section(%r)", section)
    entries = db.get_section(section)
    if not entries:
        raise ModelRetry(f"There is no section '{section}'. Call list_sections to see the options.")
    return "\n\n".join(f"## {entry['title']}\n{entry['content']}" for entry in entries)


@support_agent.output_validator
def check_reply(ctx: RunContext[None], output: AgentReply) -> AgentReply:
    if output.action == "reply" and not output.reply.strip():
        raise ModelRetry("The reply is empty. Write the email, or set action to escalate.")
    if re.search(r"\b(AI|artificial intelligence|knowledge base)\b", output.reply, re.IGNORECASE):
        raise ModelRetry("Do not mention AI or the knowledge base in the reply.")
    return output


def write_reply(thread: str, section: str) -> AgentReply:
    prompt = f"Section picked by the classifier: {section}\n\n{thread}"
    return support_agent.run_sync(prompt).output
