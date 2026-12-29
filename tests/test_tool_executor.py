import pytest
from tools.tool_registry import ToolRegistry
from tools.tool_executor import ToolExecutor
import asyncio
import json
from tools.tools import get_pod_logs
import threading
import time
from error_handling.error_classifier import ErrorCategory
from retry_policy import RetryPolicy

def test_execute_many_partial_failure(monkeypatch):

    registry = ToolRegistry()
    registry.register(get_pod_logs)

    tool_executor = ToolExecutor(registry=registry)

    # No Need of self because the python provides the instance of the object
    async def fake_execute_async(name: str, arguments: str):
        if name == "failing_tool":
            raise RuntimeError(f"Tool calling {name} Failed.")
        
        awaitable = asyncio.to_thread(tool_executor.execute, name, arguments)
        return await awaitable
    
    monkeypatch.setattr(
        tool_executor,
        "execute_async",
        fake_execute_async
    )

    tool_calls = [
        {
            "call_id": "call_001",
            "name": "get_pod_logs",
            "arguments": json.dumps({'namespace': 'production', 'pod_name': 'booking-service'})
        },
        {
            "call_id": "call_002",
            "name": "failing_tool",
            "arguments": "{}"
        }
    ]

    results = asyncio.run(
        tool_executor.execute_many(tool_calls)
    )
    assert len(results) == len(tool_calls)
    for tool_call, result in zip(tool_calls, results):
        if tool_call['name'] == "failing_tool":
            assert result == {'success': False, 'error': {'type': 'RuntimeError', 'message': 'Tool calling failing_tool Failed.', 'category': ErrorCategory.UNKNOWN}, 'call_id': 'call_002'} 
        else:
            assert result == {'success': True, 'result': {'namespace': 'production', 'pod_name': 'booking-service', 'logs': ['Missing database configuration']}, 'call_id': 'call_001'}


def test_execute_many_concurrent():

    registry = ToolRegistry()

    barrier = threading.Barrier(2)

    @registry.register
    def sample_tool(name: str):
        barrier.wait(timeout=3)
        return name

    executor = ToolExecutor(registry=registry)

    # Create two tool calls invoking sample_tool
    #       with different names and call IDs.
    tool_calls = [
        {
            "call_id": "call_001",
            "name": "sample_tool",
            "arguments": json.dumps({'name': 'sample1'})
        },
        {
            "call_id": "call_002",
            "name": "sample_tool",
            "arguments": json.dumps({'name': 'sample2'})
        }
    ]

    # TODO: Execute both using asyncio.run().
    results = asyncio.run(
        executor.execute_many(tool_calls)
    )
    assert len(results) == len(tool_calls)
    for tool_call, result in zip(tool_calls, results):
        print(result)
        name = json.loads(tool_call['arguments'])['name']
        call_id = tool_call['call_id']
        assert result == {'success': True, 'result': name, 'call_id': call_id}

def test_execute_many_cancellation_error(monkeypatch):
    registry = ToolRegistry()
    registry.register(get_pod_logs)

    tool_executor = ToolExecutor(registry=registry)

    # No Need of self because the python provides the instance of the object
    async def fake_execute_async(name: str, arguments: str):
        if name == "failing_tool":
            raise asyncio.CancelledError(f"Tool calling {name} Cancelled.")
        
        awaitable = asyncio.to_thread(tool_executor.execute, name, arguments)
        return await awaitable
    
    monkeypatch.setattr(
        tool_executor,
        "execute_async",
        fake_execute_async
    )

    tool_calls = [
        {
            "call_id": "call_002",
            "name": "failing_tool",
            "arguments": "{}"
        }
    ]
    with pytest.raises(asyncio.CancelledError) as e:
        asyncio.run(
            tool_executor.execute_many(tool_calls)
        )


@pytest.mark.parametrize(
    "timeout",
    [0, -1, float("inf"), float("-inf"), float("nan")]
)
def test_invalid_timeout(timeout):
    # Create an isolated registry
    registry = ToolRegistry()

    # Verify ToolExecutor raises ValueError
    with pytest.raises(ValueError):
        ToolExecutor(registry=registry, timeout=timeout)

def test_execute_async_timeout():

    # Create an isolated registry
    registry = ToolRegistry()
    tool_exec = ToolExecutor(registry=registry, timeout=2)

    @registry.register
    def sample_tool():
        print("Executing the Sample tool Function")
        time.sleep(10)

    tool_calls = [
        {
            "call_id": "call_001",
            "name": "sample_tool",
            "arguments": "{}"
        }
    ]

    assert asyncio.run(tool_exec.execute_many(tool_calls=tool_calls))==[{'success': False, 'error': {'type': 'TimeoutError', 'message': "Tool 'sample_tool' execution timed out after 2 seconds", 'category': ErrorCategory.TRANSIENT}, 'call_id':'call_001'}]

def test_execute_tool_connection_refused():

    # Create an isolated registry
    registry = ToolRegistry()
    tool_exec = ToolExecutor(registry=registry, timeout=2)

    @registry.register
    def sample_tool():
        raise ConnectionRefusedError("Connection Refused Error..")

    tool_calls = [
        {
            "call_id": "call_001",
            "name": "sample_tool",
            "arguments": "{}"
        }
    ]

    assert asyncio.run(tool_exec.execute_many(tool_calls=tool_calls))==[{'success': False, 'error': {'type': 'ConnectionRefusedError', 'message': "Connection Refused Error..", 'category': ErrorCategory.TRANSIENT}, 'call_id': 'call_001'}]


def test_retry_transient_then_success(monkeypatch):

    registry = ToolRegistry()
    policy = RetryPolicy(max_attempts=3)

    executor = ToolExecutor(
        registry=registry,
        retry_policy=policy
    )

    attempts = 0
    sleep_calls = []
    async def fake_sleep(delay):
        sleep_calls.append(delay)
    
    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    @registry.register(idempotent=True)
    def sample_tool():
        nonlocal attempts

        attempts += 1

        # Your implementation
        if attempts < 3:
            raise ConnectionRefusedError("Connection refused error.")
        
        return "success"

    
    tool_calls = [
        {
            "call_id": "call_001",
            "name": "sample_tool",
            "arguments": "{}"
        }
    ]
    assert asyncio.run(executor.execute_many(tool_calls=tool_calls)) == [{'success': True, 'result': 'success', 'call_id': 'call_001'}]

    assert attempts == 3
    assert len(sleep_calls) == 2
    print(f"Sleep Calls: {sleep_calls}")


def test_retry_failure(monkeypatch):

    registry = ToolRegistry()
    policy = RetryPolicy(max_attempts=3)

    executor = ToolExecutor(
        registry=registry,
        retry_policy=policy
    )

    attempts = 0
    sleep_calls = []
    async def fake_sleep(delay):
        sleep_calls.append(delay)
    
    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    @registry.register(idempotent=True)
    def sample_tool():
        nonlocal attempts

        attempts += 1

        # Your implementation
        if attempts <= 3:
            raise ConnectionRefusedError("Connection refused error.")
        
        return "success"

    
    tool_calls = [
        {
            "call_id": "call_001",
            "name": "sample_tool",
            "arguments": "{}"
        }
    ]
    assert asyncio.run(executor.execute_many(tool_calls=tool_calls)) == [{'success': False, 'error': {'type': 'ConnectionRefusedError', 'message': 'Connection refused error.', 'category': ErrorCategory.TRANSIENT}, 'call_id': 'call_001'}]

def test_retry_non_idempotent(monkeypatch):

    registry = ToolRegistry()
    policy = RetryPolicy(max_attempts=3)

    executor = ToolExecutor(
        registry=registry,
        retry_policy=policy
    )

    attempts = 0
    sleep_calls = []
    async def fake_sleep(delay):
        sleep_calls.append(delay)
    
    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    @registry.register(idempotent=False)
    def sample_tool():
        nonlocal attempts

        attempts += 1

        # Your implementation
        raise ConnectionRefusedError("Connection refused error.")

    tool_calls = [
        {
            "call_id": "call_001",
            "name": "sample_tool",
            "arguments": "{}"
        }
    ]
    assert asyncio.run(executor.execute_many(tool_calls=tool_calls)) == [{'success': False, 'error': {'type': 'ConnectionRefusedError', 'message': 'Connection refused error.', 'category': ErrorCategory.TRANSIENT}, 'call_id': 'call_001'}]
    assert attempts == 1
    assert len(sleep_calls) == 0


@pytest.mark.parametrize(
    "exception, expected_category",
    [
        (
            ValueError("Invalid argument"),
            ErrorCategory.PERMANENT
        ),
        (
            TypeError("Invalid type"),
            ErrorCategory.PERMANENT
        ),
        (
            RuntimeError("Unexpected failure"),
            ErrorCategory.UNKNOWN
        )
    ]
)
def test_retry_non_transient(
    monkeypatch,
    exception,
    expected_category
):

    registry = ToolRegistry()
    policy = RetryPolicy(max_attempts=3)

    executor = ToolExecutor(
        registry=registry,
        retry_policy=policy
    )

    attempts = 0
    sleep_calls = []
    async def fake_sleep(delay):
        sleep_calls.append(delay)
    
    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    @registry.register(idempotent=True)
    def sample_tool():
        nonlocal attempts

        attempts += 1

        # Your implementation
        raise exception

    tool_calls = [
        {
            "call_id": "call_001",
            "name": "sample_tool",
            "arguments": "{}"
        }
    ]
    assert asyncio.run(executor.execute_many(tool_calls=tool_calls)) == [{'success': False, 'error': {'type': type(exception).__name__, 'message': str(exception), 'category': expected_category}, 'call_id': 'call_001'}]
    assert attempts == 1
    assert len(sleep_calls) == 0


def test_retry_timeout_error(monkeypatch):

    registry = ToolRegistry()
    policy = RetryPolicy(max_attempts=3)

    executor = ToolExecutor(
        registry=registry,
        retry_policy=policy
    )

    attempts = 0
    sleep_calls = []
    async def fake_sleep(delay):
        sleep_calls.append(delay)
    
    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    @registry.register(idempotent=True)
    def sample_tool():
        nonlocal attempts

        attempts += 1

        # Your implementation
        raise TimeoutError("Tool execution timed out")

    tool_calls = [
        {
            "call_id": "call_001",
            "name": "sample_tool",
            "arguments": "{}"
        }
    ]
    assert asyncio.run(executor.execute_many(tool_calls=tool_calls)) == [{'success': False, 'error': {'type': 'TimeoutError', 'message': 'Tool execution timed out', 'category': ErrorCategory.TRANSIENT}, 'call_id': 'call_001'}]
    assert attempts == 1
    assert len(sleep_calls) == 0


def test_retry_executor_timeout(monkeypatch):

    registry = ToolRegistry()
    policy = RetryPolicy(max_attempts=3)

    executor = ToolExecutor(
        registry=registry,
        retry_policy=policy,
        timeout = 0.1,
    )

    attempts = 0
    sleep_calls = []
    async def fake_sleep(delay):
        sleep_calls.append(delay)
    
    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    @registry.register(idempotent=True)
    def sample_tool():
        nonlocal attempts

        attempts += 1

        # Your implementation
        time.sleep(0.5)

    tool_calls = [
        {
            "call_id": "call_001",
            "name": "sample_tool",
            "arguments": "{}"
        }
    ]
    assert asyncio.run(executor.execute_many(tool_calls=tool_calls)) == [{'success': False, 'error': {'type': 'TimeoutError', 'message': 'Tool \'sample_tool\' execution timed out after 0.1 seconds', 'category': ErrorCategory.TRANSIENT}, 'call_id': 'call_001'}]
    assert attempts == 1
    assert len(sleep_calls) == 0

def test_retry_cancellation_during_backoff(monkeypatch):

    registry = ToolRegistry()
    policy = RetryPolicy(max_attempts=3)

    executor = ToolExecutor(
        registry=registry,
        retry_policy=policy,
    )

    attempts = 0
    sleep_calls = []
    async def fake_sleep(delay):
        sleep_calls.append(delay)
        raise asyncio.CancelledError("Cancelling the couroutine.")
    
    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    @registry.register(idempotent=True)
    def sample_tool():
        nonlocal attempts

        attempts += 1

        # Your implementation
        raise ConnectionRefusedError("Refusing the connection.")

    tool_calls = [
        {
            "call_id": "call_001",
            "name": "sample_tool",
            "arguments": "{}"
        }
    ]

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(executor.execute_many(tool_calls=tool_calls))
    assert attempts == 1
    assert len(sleep_calls) == 1


def test_retry_success_immediate(monkeypatch):

    registry = ToolRegistry()
    policy = RetryPolicy(max_attempts=3)

    executor = ToolExecutor(
        registry=registry,
        retry_policy=policy
    )

    attempts = 0
    sleep_calls = []
    async def fake_sleep(delay):
        sleep_calls.append(delay)
    
    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    @registry.register(idempotent=True)
    def sample_tool():
        nonlocal attempts

        attempts += 1

        return "success"

    
    tool_calls = [
        {
            "call_id": "call_001",
            "name": "sample_tool",
            "arguments": "{}"
        }
    ]
    assert asyncio.run(executor.execute_many(tool_calls=tool_calls)) == [{'success': True, 'result': 'success', 'call_id': 'call_001'}]

    assert attempts == 1
    assert len(sleep_calls) == 0
    print(f"Sleep Calls: {sleep_calls}")