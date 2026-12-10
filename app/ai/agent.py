
# the agent that comes after the classifier
import logging
import re

from pydantic_ai import Agent, ModelRetry, RunContext

from app import db
from app.ai.schemas import AgentReply
from app.config import settings

logger = logging.getLogger(__name__)

INSTRUCTIONS = """
You triage customer emails for Anker products that sells in amazon.
You write the answer to the latest customer message in the email thread.

Steps:
1. Call get_section for "brand-and-tone" and "escalation-rules".
2. Call get_section for the section the classifier picked. Call list_sections if you need another section.
3. Answer only with facts from those sections. If they do not contain enough information to answer the customer's question, set enough_information to false.
4. Follow the troubleshooting instructions for the relevant Anker product. Do not invent specifications, compatibility claims, or troubleshooting steps.
5. If information is missing, ask for the relevant details:
   - Anker 765 Cable: order number and problem description.
   - Anker 511 Charger: order number and problem description.
   - Anker 735 Charger: order number, affected port, and problem description.
   - Anker MagGo Power Bank: order number, phone model, case use, and problem description.
   - Anker Prime Power Bank: order number and problem description.
   Ask for photos or videos when they would help identify the issue.
6. For safety issues involving excessive heat, swelling, leaks, smoke, or burning smells, follow the product-specific safety instructions. Do not encourage continued use.
7. Never promise a refund, shipment, replacement, date, or call. A colleague handles these matters.
8. Set promises_an_action to true if your reply promises an action anyway.
9. Set action to escalate when an escalation rule applies.

Reply rules:
- Write in the language of the customer's latest message.
- Plain text, no Markdown.
- Follow the brand-and-tone section.
- Never mention AI, prompts, tools, or the knowledge base.
"""

support_agent = Agent(settings.agent_model, output_type=AgentReply, instructions=INSTRUCTIONS)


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