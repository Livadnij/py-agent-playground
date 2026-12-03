import logging

from src.tracing import Tracer
from src.validators.context import ValidatorContext
from src.validators.registry import VALIDATORS

logger = logging.getLogger(__name__)


EXPENSIVE_VALIDATORS = {"evaluator"}

async def validator_runner(
    validators: list[str], context: ValidatorContext, tracer: Tracer
) -> list[str]:
    failures = []

    for name in validators:
        validator = VALIDATORS.get(name)

        if not validator:
            logger.error("Validator with name '%s' does not exist", name)
            continue

        if failures and name in EXPENSIVE_VALIDATORS:
            continue

        try:
            result = await validator(context)
        except Exception as e:
            logger.exception("Validator '%s' crashed", name)
            tracer.emit("validation_error", validator=name, error=f"{type(e).__name__}: {e}")
            continue

        tracer.emit(
            "validation", validator=name, passed=result.passed, message=result.message
        )

        if not result.passed:
            failures.append(result.message)

    return failures


def format_feedback(failures: list[str]) -> str:
    lines = [f"{number}. {message}" for number, message in enumerate(failures, start=1)]
    return (
        "Automatic check failed. Fix the issues below and reply with the corrected answer only.\n"
        + "\n".join(lines)
    )