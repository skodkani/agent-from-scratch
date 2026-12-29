from error_handling.error_classifier import ErrorCategory

from tools.tool_metadata import ToolMetadata

import random
import math

class RetryPolicy:

    def __init__(self, max_attempts: int =3, base_delay: float = 1.0, max_delay: float = 10.0):
        if type(max_attempts) is not int or max_attempts <1:
            raise ValueError(f"{type(self).__name__} - Invalid Max Attempt provided. Got : {max_attempts}")

        if (
            type(base_delay) not in (float, int)
            or base_delay <= 0
            or not math.isfinite(base_delay)
        ):
            raise ValueError(f"{type(self).__name__} - Invalid Max Attempt provided. Got : {base_delay}")

        if (
            type(max_delay) not in (float, int)
            or max_delay <= 0
            or base_delay > max_delay
            or not math.isfinite(max_delay)
        ):
            raise ValueError(f"{type(self).__name__} - Invalid Max Attempt provided. Got : {max_delay}")


        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.max_delay= max_delay


    def should_retry(
            self,
            metadata: ToolMetadata,
            category: ErrorCategory,
            attempt: int,
    ) -> bool:
        return (
            metadata.idempotent
            and category == ErrorCategory.TRANSIENT
            and attempt < self.max_attempts
        )

    def calculate_delay(self, attempt: int) -> float:
        if type(attempt) is not int or attempt < 1:
            raise ValueError(f"{type(self).__name__} : attempt passed to the calculated_delay function is less than 0.")

        # base delay
        back_off = self.base_delay * pow(2, attempt-1)

        # Exponential backoff delay 
        capped_backoff = min(self.max_delay, back_off)

        # Return the min of the 0 or calculated base delay.
        return random.uniform(0, capped_backoff)


if __name__ == "__main__":

    policy = RetryPolicy(
        max_attempts=7,
        base_delay=1.0,
        max_delay=10.0
    )

    for attempt in range(1, 7):
        print(attempt, policy.calculate_delay(attempt))