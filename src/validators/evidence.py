from src.validators.context import ValidatorContext
from src.validators.result import ValidatorReturn, failed, ok
from src.validators.registry import validator


@validator
async def used_tools(context: ValidatorContext) -> ValidatorReturn:
    if context.tool_outputs:
        return ok()

    return failed(
        "You answered without using any tool, so the answer is not based on real data. Call the tools you were given and answer only from their results."
    )