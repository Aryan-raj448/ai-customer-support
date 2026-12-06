# %%
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent if "__file__" in globals() else Path.cwd()
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from playground.common import configure_logging, run_case  # noqa: E402

# %%
VERBOSE = True
HAS_ATTACHMENTS = False
SUBJECT = "Refund NOW"
QUESTION = """
This is the worst shelf I ever bought. I want my money back today.
""".strip()

# %%
configure_logging(verbose=VERBOSE)
decision = run_case(
    title="Single Customer Question",
    subject=SUBJECT,
    messages=[("customer", QUESTION)],
    has_attachments=HAS_ATTACHMENTS,
)
print(decision.model_dump_json(indent=6))
# %%
