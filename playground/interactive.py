import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent if "__file__" in globals() else Path.cwd()
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.ai.decide import decide  # noqa: E402
from playground.common import build_thread, configure_logging, print_decision  # noqa: E402

VERBOSE = True


def main() -> None:
    configure_logging(verbose=VERBOSE)

    print("Harbor & Pine AI Pipeline Playground (type 'quit' to exit, 'reset' for a new thread)")
    subject = input("Subject [Customer support question]: ").strip() or "Customer support question"
    messages: list[tuple[str, str]] = []

    while True:
        print("\nEnter customer message (blank line to send, or 'quit'/'reset'):")
        lines: list[str] = []
        while True:
            line = input()
            if not lines and line.strip().lower() in {"quit", "exit"}:
                return
            if not lines and line.strip().lower() == "reset":
                messages.clear()
                subject = input("New subject [Customer support question]: ").strip() or "Customer support question"
                print("Thread reset.")
                break
            if line == "" and lines:
                break
            lines.append(line)

        if not lines:
            continue

        customer_msg = "\n".join(lines).strip()
        attach_raw = input("Simulate attachment? [y/N]: ").strip().lower()
        has_attachments = attach_raw in {"y", "yes"}

        messages.append(("customer", customer_msg))
        thread = build_thread(subject, messages)

        print("\n--- Pipeline Decision ---")
        decision = decide(thread, has_attachments=has_attachments)
        print_decision(decision)

        messages.append(("support", decision.reply))


if __name__ == "__main__":
    main()
