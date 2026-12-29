import pytest
from retry_policy import RetryPolicy
from tools.tool_metadata import ToolMetadata
from error_handling.error_classifier import ErrorCategory
import random

@pytest.mark.parametrize(
        ("args"),
        [
            (3),
            (1)
        ]

)
def test_retry_policy_max_attempts_positive(args):
    rp = RetryPolicy(max_attempts=args)
    assert rp.max_attempts == args

@pytest.mark.parametrize(
        ("args", "error"),
        [
            (0, ValueError)
        ]

)
def test_retry_policy_max_attempts_negative(args, error):
    with pytest.raises(error):
        RetryPolicy(max_attempts=args)


@pytest.mark.parametrize(
    "idempotent, category, attempt, expected",
    [
        # Your test cases
        (True, ErrorCategory.TRANSIENT, 2, True),
        (True, ErrorCategory.PERMANENT, 2, False),
        (True, ErrorCategory.UNKNOWN, 2, False),
        (True, ErrorCategory.TRANSIENT, 3, False),
        (False, ErrorCategory.TRANSIENT, 1, False),


    ]
)
def test_should_retry(idempotent, category, attempt, expected):

    policy = RetryPolicy(max_attempts=3)

    # Create ToolMetadata
    def sample_tool():
        pass

    tm = ToolMetadata(func=sample_tool, idempotent=idempotent)

    # Invoke should_retry()
    retry = policy.should_retry(metadata=tm, category=category, attempt=attempt)
    # Assert the result
    assert retry is expected


@pytest.mark.parametrize(
    "attempt, expected_backoff,expected_delay",
    [
        # Your test cases
        (2, 2.0, 1.0),
        (2, 2.0, 1.0),
        (3, 4.0, 2.0),
        (4, 8.0, 4.0),
        (5, 10.0, 5.0),
        (6, 10.0, 5.0),
    ]
)
def test_calculate_delay(attempt, expected_backoff, expected_delay, monkeypatch):

    policy = RetryPolicy(max_attempts=attempt)
    # Fake random uniform:
    def fake_random_uniform(lower, upper):
        assert lower == 0
        assert upper == expected_backoff
        return upper/2


    # Monkey patch the random.uniform
    monkeypatch.setattr("retry_policy.random.uniform", fake_random_uniform)

    assert policy.calculate_delay(attempt) == expected_delay
