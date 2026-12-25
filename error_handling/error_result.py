from error_handling.error_classifier import classify_error

def build_error_result(exception: Exception) -> dict:
    result = {'success': False}

    result['error'] = {}
    result['error']['type'] = type(exception).__name__
    result['error']['message'] = str(exception)
    result['error']['category'] = classify_error(exception=exception)

    return result