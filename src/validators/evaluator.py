import logging

from src.validators.context import ValidatorContext
from src.validators.result import ValidatorReturn, failed, ok
from src.validators.registry import validator

logger = logging.getLogger(__name__)

EVIDENCE_MAX_CHARS = 6000
ANSWER_MAX_CHARS = 4000


def build_evidence(tool_outputs: list[str]) -> str:
    if not tool_outputs:
        return ""

    per_output = EVIDENCE_MAX_CHARS // len(tool_outputs)
    parts = []
    for number, output in enumerate(tool_outputs, start=1):
        text = output if len(output) <= per_output else f"{output[:per_output]}... (cut)"
        parts.append(f"[tool output {number}]\n{text}")
    return "\n\n".join(parts)


def build_message(context: ValidatorContext) -> str:
    answer = (context.result.text or "")[:ANSWER_MAX_CHARS]
    return (
        f"TASK\n{context.original_task}\n\n"
        f"ANSWER\n{answer}\n\n"
        f"EVIDENCE\n{build_evidence(context.tool_outputs)}"
    )


@validator
async def evaluator(context: ValidatorContext) -> ValidatorReturn:
    reply = await context.ask_evaluator(build_message(context))

    lines = [line.strip() for line in reply.splitlines() if line.strip()]
    verdict = lines[0].strip("*`#: ").upper() if lines else ""

    if verdict.startswith("PASS"):
        return ok()

    if verdict.startswith("FAIL"):
        details = " ".join(lines[1:]) or (
            "Check every claim against your tool results and remove the ones they do not support."
        )
        return failed(
            "A reviewer checked your answer against your tool results and rejected it. " + details
        )

    logger.warning("Evaluator replied in an unexpected format: %r", reply[:200])
    return ok()