import asyncio
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent if "__file__" in globals() else Path.cwd()
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.ai.decide import decide  # noqa: E402
from app.ai.schemas import Decision  # noqa: E402


def _allow_nested_event_loop() -> None:
    """Allow Pydantic AI's run_sync() inside IPython/Jupyter's running event loop."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return
    import nest_asyncio

    nest_asyncio.apply()


_allow_nested_event_loop()


def configure_logging(verbose: bool = False) -> None:
    """Configure logging so AI tool calls can be inspected when verbose is enabled."""
    level = logging.INFO if verbose else logging.WARNING
    logging.basicConfig(level=level, format="%(levelname)s %(name)s: %(message)s")


def build_thread(
    subject: str,
    messages: list[tuple[str, str]],
    customer_email: str = "customer@example.com",
    support_email: str = "support@harborandpine.com",
) -> str:
    """Format a thread in the same plain-text layout as app.gmail.format_thread."""
    parts = [f"Subject: {subject}"]
    for role, body in messages:
        if role == "customer":
            parts.append(f"Customer ({customer_email}):\n{body.strip()}")
        else:
            parts.append(f"Harbor & Pine support ({support_email}):\n{body.strip()}")
    return "\n\n".join(parts)


def print_decision(decision: Decision) -> None:
    """Print the pipeline decision in a readable format."""
    print(f"Action         : {decision.action}")
    print(f"Section        : {decision.section}")
    print(f"Reason         : {decision.reason}")
    if decision.proposed_action:
        print(f"Proposed action: {decision.proposed_action}")
    print("\n--- Reply ---")
    print(decision.reply)
    print("-------------")


def run_case(
    title: str,
    subject: str,
    messages: list[tuple[str, str]],
    has_attachments: bool = False,
) -> Decision:
    """Build a thread, run the AI decision pipeline, and print both input and output."""
    _allow_nested_event_loop()
    thread = build_thread(subject, messages)
    print(f"\n=== {title} ===")
    if has_attachments:
        print("[Has attachments: True]")
    print(thread)
    print("\n--- Pipeline Decision ---")
    decision = decide(thread, has_attachments=has_attachments)
    print_decision(decision)
    return decision
