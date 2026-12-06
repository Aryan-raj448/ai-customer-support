import logging
import random
import time
from dataclasses import dataclass

from pydantic_ai.exceptions import (
    ModelAPIError,
    ModelConnectionError,
    ModelHTTPError,
    ModelRateLimitError,
    ModelTimeoutError,
    ModelUnavailableError,
)
from pydantic_evals import Case, Dataset
from pydantic_evals.evaluators import Evaluator, EvaluatorContext

from app.ai.decide import decide
from app.ai.schemas import Decision
from evals.golden_emails import GOLDEN_EMAILS

logger = logging.getLogger(__name__)

MAX_CONCURRENCY = 1
MAX_RETRIES = 6
BASE_DELAY_SECONDS = 5.0
MAX_DELAY_SECONDS = 65.0
RETRYABLE_STATUS_CODES = {429, 502, 503, 529}


@dataclass
class SectionMatches(Evaluator):
    def evaluate(self, ctx: EvaluatorContext) -> bool:
        return ctx.output.section == ctx.expected_output["section"]


@dataclass
class ActionMatches(Evaluator):
    def evaluate(self, ctx: EvaluatorContext) -> bool:
        return ctx.output.action == ctx.expected_output["action"]


def _is_retryable(error: BaseException) -> bool:
    if isinstance(
        error,
        (ModelRateLimitError, ModelUnavailableError, ModelTimeoutError, ModelConnectionError),
    ):
        return True
    return isinstance(error, ModelHTTPError) and error.status_code in RETRYABLE_STATUS_CODES


def _retry_delay(error: BaseException, attempt: int) -> float:
    backoff = min(MAX_DELAY_SECONDS, BASE_DELAY_SECONDS * (2**attempt))
    retry_after = error.retry_after if isinstance(error, ModelAPIError) else None
    wait_seconds = max(retry_after, 1.0) if retry_after is not None else backoff
    return wait_seconds + random.uniform(0.5, 2.0)


def run_pipeline(email: str) -> Decision:
    for attempt in range(MAX_RETRIES + 1):
        try:
            return decide(email)
        except Exception as error:
            if attempt >= MAX_RETRIES or not _is_retryable(error):
                raise
            delay = _retry_delay(error, attempt)
            logger.warning(
                "Rate-limited/transient API error (%s); retrying in %.1fs (attempt %d/%d)",
                type(error).__name__,
                delay,
                attempt + 1,
                MAX_RETRIES,
            )
            time.sleep(delay)
    raise AssertionError("Unreachable")


dataset = Dataset(
    name="golden-emails",
    cases=[
        Case(
            name=case["name"],
            inputs=case["email"],
            expected_output={"section": case["section"], "action": case["action"]},
        )
        for case in GOLDEN_EMAILS
    ],
    evaluators=[SectionMatches(), ActionMatches()],
)

if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    report = dataset.evaluate_sync(run_pipeline, max_concurrency=MAX_CONCURRENCY)
    report.print(include_input=False, include_output=True, include_durations=False)
