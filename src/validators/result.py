from dataclasses import dataclass

@dataclass
class ValidatorReturn:
    passed: bool
    message: str = ""

    def __post_init__(self):
        if not self.passed and not self.message:
            raise ValueError("A failed validation must have a message for the agent.")

def ok() -> ValidatorReturn:
    return ValidatorReturn(True)

def failed(message: str) -> ValidatorReturn:
    return ValidatorReturn(False, message)