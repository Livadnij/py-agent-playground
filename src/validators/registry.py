VALIDATORS = {}


def validator(func):
    VALIDATORS[func.__name__] = func
    
    return func