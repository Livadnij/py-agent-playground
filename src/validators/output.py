import re

from src.tools.registry import TOOLS
from src.validators.context import ValidatorContext
from src.validators.registry import validator
from src.validators.result import ValidatorReturn, failed, ok

LEAKED_TOKENS = ("<tool_call|>", "<|tool_call>", '<|"|>')


@validator
async def no_leaked_tool_calls(context: ValidatorContext) -> ValidatorReturn:
    text = context.result.text or ""

    if any(token in text for token in LEAKED_TOKENS):
        return failed(
            "Your answer contains raw tool call markup. Call the tool through the tool interface instead of writing it as text."
        )

    names = "|".join(re.escape(name) for name in TOOLS)
    if names and re.search(rf"^\s*(?:call:)?(?:{names})\s*[{{(]", text, re.MULTILINE):
        return failed(
            "Your answer looks like a tool call written as text. Call the tool through the tool interface and write the final answer only after you receive its result."
        )

    return ok()