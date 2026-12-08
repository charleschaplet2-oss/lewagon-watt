
class InputError(Exception):
    """Base class for errors caused by bad user input (mapped to HTTP 4xx)."""
    status_code = 400

    def __init__(self, message: str = "Invalid input"):
        super().__init__(message)
        self.message = message

class InvalidNpzFileError(InputError):
    pass

class InvalidShapeError(InputError):
    pass

class TooManySamplesError(InputError):
    status_code = 413
