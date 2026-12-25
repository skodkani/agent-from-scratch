import pytest

from error_handling.error_classifier import (
    ErrorCategory,
    classify_error,
)
from error_handling.error_result import build_error_result

import json 

@pytest.mark.parametrize(
    "error, expected",
    [
        (
            ConnectionError("Connection Timeout.."),
            ErrorCategory.TRANSIENT
        ),
        (
            ConnectionRefusedError("Connection Refused.."),
            ErrorCategory.TRANSIENT
        ),
        (
            ConnectionResetError("Connection Reset.."),
            ErrorCategory.TRANSIENT
        ),
        (
            ValueError("Value passed is  not correct.."),
            ErrorCategory.PERMANENT
        ),
        (
            TimeoutError("Timeout Error.."),
            ErrorCategory.TRANSIENT
        ),
    ]
)
def test_error_classifier(error, expected):
    assert classify_error(error) is expected


def test_error_classifier_json_serilization():
    result = {"category": ErrorCategory.TRANSIENT}

    assert json.loads(json.dumps(result)) == {"category": "transient"}

@pytest.mark.parametrize(
        "exception, expected",
        [
            (
                ConnectionError("Connection Timeout.."),
                {'success':False, 'error': {'type': 'ConnectionError', 'message': "Connection Timeout..", 'category': ErrorCategory.TRANSIENT}}
            ),
            (
                ValueError("Value passed is not correct"),
                {'success':False, 'error': {'type': 'ValueError', 'message': "Value passed is not correct", 'category': ErrorCategory.PERMANENT}}
            ),
            (
                RuntimeError("Value passed is not correct"),
                {'success':False, 'error': {'type': 'RuntimeError', 'message': "Value passed is not correct", 'category': ErrorCategory.UNKNOWN}}
            ),
        ]
)
def test_error_classifier_build_result(exception, expected):
    assert build_error_result(exception=exception) == expected
