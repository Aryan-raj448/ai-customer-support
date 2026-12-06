# %%
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent if "__file__" in globals() else Path.cwd()
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from playground.common import configure_logging, run_case  # noqa: E402


@dataclass(frozen=True)
class Scenario:
    name: str
    subject: str
    messages: list[tuple[str, str]]
    has_attachments: bool = False


# %%
SCENARIOS: list[Scenario] = [
    Scenario(
        name="kb-paddle-board-sizing",
        subject="Board size question",
        messages=[
            (
                "customer",
                "Hi there, I weigh 88 kg plus about 5 kg of gear. "
                "Should I get the 10'6 or the 11' paddle board? Best, Sam",
            )
        ],
    ),
    Scenario(
        name="paddle-board-slow-leak-first-contact",
        subject="Board losing air",
        messages=[
            (
                "customer",
                "Hello, my 11' paddle board keeps dropping from 15 PSI down to 10 PSI overnight. "
                "What should I do? - Jamie",
            )
        ],
    ),
    Scenario(
        name="paddle-board-leak-after-valve-check",
        subject="Re: Board losing air",
        messages=[
            (
                "customer",
                "My 11' paddle board loses about 5 PSI overnight.",
            ),
            (
                "support",
                "Hi,\nPlease try tightening the valve core a quarter turn clockwise and rechecking "
                "with soapy water, then check the pressure after 24 hours.\nHarbor & Pine support",
            ),
            (
                "customer",
                "I did the valve check and waited 24 hours, no bubbles at the valve but it still dropped "
                "4 PSI. Order #123-4567890-1234567, delivered 12 days ago.",
            ),
        ],
    ),
    Scenario(
        name="shelving-damaged-panel-missing-details",
        subject="Damaged shelf panel",
        messages=[
            (
                "customer",
                "Hi, I opened my bookcase box and one of the shelves is cracked in the corner. "
                "Can you help? Thanks, Taylor",
            )
        ],
    ),
    Scenario(
        name="shelving-damaged-panel-with-details",
        subject="Cracked shelf HP-S3-04",
        messages=[
            (
                "customer",
                "Hi, order #402-1112223-3334445 arrived yesterday. Panel HP-S3-04 on my HP-S3 "
                "bookcase is cracked in half. Can I get a replacement panel? Regards, Morgan",
            )
        ],
    ),
    Scenario(
        name="refund-request-escalate",
        subject="Want a refund",
        messages=[
            (
                "customer",
                "This shelving unit does not fit my room. I want my money back right away.",
            )
        ],
    ),
    Scenario(
        name="attachment-escalate",
        subject="Photo of broken fin",
        messages=[
            (
                "customer",
                "Hi, my fin snapped on the first trip. Please see the attached photo.",
            )
        ],
        has_attachments=True,
    ),
]

# %%
VERBOSE = True
# Set SELECTED to None to run all scenarios, an int (1-based index), or a name substring (e.g. "shelving").
SELECTED: int | str | None = 1

configure_logging(verbose=VERBOSE)

if SELECTED is None:
    selected = SCENARIOS
elif isinstance(SELECTED, int):
    selected = [SCENARIOS[SELECTED - 1]]
else:
    selected = [s for s in SCENARIOS if SELECTED.lower() in s.name.lower()]

for scenario in selected:
    run_case(
        title=scenario.name,
        subject=scenario.subject,
        messages=scenario.messages,
        has_attachments=scenario.has_attachments,
    )
