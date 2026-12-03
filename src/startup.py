import inspect
import json
import logging

from src.roles import ROLES
from src.tools.registry import TOOLS
from src.validators.registry import VALIDATORS


def validate_roles():
    errors = []

    for role, value in ROLES.items():
        for tool_name in value['tools']:
            tool = TOOLS.get(tool_name)
            if not tool:
                logging.error(f"Role '{role}' lists tool '{tool_name}', but it is not registered")
                continue
            if not inspect.iscoroutinefunction(tool["function"]):
                logging.error(f"Function '{tool_name}' is not a coroutine.")

        for validator_name in value['validators']:
            if validator_name not in VALIDATORS:
                errors.append(f"Role '{role}' lists validator '{validator_name}', but it is not registered")

    if errors:
        raise ValueError("Invalid role configuration.\n" + "\n".join(errors))


def startup():
    validate_roles()
    for name, tool in TOOLS.items():
        logging.debug(f"{name}\n{json.dumps(tool['schema'], indent=2)}")