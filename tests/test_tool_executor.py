import pytest
from tool_registry import  ToolRegistry
from tool_executor import ToolExecutor
import asyncio
import json
from tools import get_pod_logs
import threading
import time
from error_handling.error_classifier import ErrorCategory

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
            assert result == {'success': False, 'error': 'Tool calling failing_tool Failed.', 'call_id': 'call_002'}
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

    assert asyncio.run(tool_exec.execute_many(tool_calls=tool_calls))==[{'success': False, 'error': f"Tool 'sample_tool' execution timed out", 'call_id':'call_001'}]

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
