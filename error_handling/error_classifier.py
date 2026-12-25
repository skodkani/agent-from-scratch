from enum import StrEnum
from error_handling.exceptions import PermanentToolError

# We need to use the StrEnum since we need to serialize the resulting dictionay into json.
class ErrorCategory(StrEnum):
    TRANSIENT = "transient"
    PERMANENT = "permanent"
    UNKNOWN = "unknown"


def classify_error(exception: Exception) -> ErrorCategory:

    if isinstance(exception, (ConnectionError, TimeoutError)):
        return ErrorCategory.TRANSIENT

    if isinstance(exception, (ValueError, TypeError, PermissionError, PermanentToolError)):
        return ErrorCategory.PERMANENT

    return ErrorCategory.UNKNOWN


