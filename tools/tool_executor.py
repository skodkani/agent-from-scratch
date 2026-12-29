import json
import inspect
from tools.tool_registry import ToolRegistry
import asyncio
import math

from error_handling.exceptions import ToolNotFoundError

from error_handling.error_result import build_error_result
from retry_policy import RetryPolicy
from error_handling.error_classifier import ErrorCategory

class ToolExecutor: 
    def __init__(self, registry: ToolRegistry, retry_policy: RetryPolicy | None=None, timeout: float=10.0):

        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError(f"Timeout passed to the Tool Executor is not valid. Got {timeout}")

        self.registry = registry
        self.timeout = timeout

        self.retry_policy = (
            retry_policy if retry_policy is None else RetryPolicy()
        )

    def execute(self, name: str, arguments: str):
        # Json Deserialization
        
        try:
            arguments = json.loads(arguments)
        except json.JSONDecodeError as e:
            # Json Decode failure
            return build_error_result(e)

        ## Argument passed not a dictionary
        if not (isinstance(arguments, dict)):
            return build_error_result(ValueError(f"Argument passed is not a dictionary. Got {arguments}"))

        ## Get the function object
        try:
            func = self.registry.get(name)
        except KeyError:
            # Fuction name is not in the tool registry
            return build_error_result(ToolNotFoundError(f"Function is not in the registry, Got {name}"))

        ## Check if the passed in tool arguments are defined in the function.
        # Bind help us to check that
        signature = inspect.signature(func)
        try:
            bound = signature.bind(**arguments)
        except TypeError as e:
            ## Arguments passed are not correct.
            return build_error_result(e)

        # Check for the type of the argument passed from LLM is correct or not.
        # Signature object has the parameters and it annotations.
        # Binding object has hte parameter and the value passed.
        for key, value in bound.arguments.items():


            expected_type = signature.parameters[key].annotation

            ## if the annotation is not defined in the function skip checking the type of the parameter
            if expected_type is inspect.Parameter.empty:
                continue

            if type(value) is not expected_type:
                return build_error_result(TypeError(f"Parameter \'{key}\' expects {expected_type.__name__} but received {type(value).__name__}"))        
        try:
            #print(f"Executing the func {func} Argument: {arguments}")
            output = func(**arguments)
        except  Exception as e:
            return build_error_result(e)
        else:
            return {"success" : True, "result": output}

    async def _execute_once(self, name: str, arguments: str):
        awaitable = asyncio.to_thread(self.execute, name, arguments)
        try:
            result = await asyncio.wait_for(awaitable, timeout=self.timeout)
        except asyncio.TimeoutError:
            result = build_error_result(TimeoutError(f"Tool '{name}' execution timed out after {self.timeout} seconds"))
        return result

    async def execute_async(self, name: str, arguments: str):
        for attempt in range(1, self.retry_policy.max_attempts+1):
            result = await self._execute_once(name=name, arguments=arguments)

            # Result success
            if result['success']:
                return result

            # Skipping timeout error for retry.
            exception_type = result['error']['type']
            if exception_type == "TimeoutError":
                return result
            
            # Category.
            category =  result['error']['category']
            if category != ErrorCategory.TRANSIENT:
                return result
            
            # Tool Metadata
            tool_metadata = self.registry.get_metadata(name=name)

            # Should the tool be tried out.
            if not self.retry_policy.should_retry(metadata=tool_metadata, category=category, attempt=attempt):
                return result

            # Sleep before retry
            await asyncio.sleep(self.retry_policy.calculate_delay(attempt=attempt))
        return result

    async def execute_many(self, tool_calls: list[dict]) -> list[dict]:
        if not tool_calls:
            return []
        
        # Coroutine object
        couroutine_obj = []

        # Function couroute
        for tool_call in tool_calls:
            couroutine_obj.append(self.execute_async(tool_call['name'], tool_call['arguments']))

        result = await asyncio.gather(*couroutine_obj, return_exceptions=True)

        normalized_output = []

        for tool_call, output in zip(tool_calls, result):

            if isinstance(output, asyncio.CancelledError):
                raise output
    
            if isinstance(output, Exception):
                output = build_error_result(output)
                #output = {'success': False, 'error': str(output)}

    
            output["call_id"] = tool_call["call_id"]

            normalized_output.append(output)
        
        return normalized_output

if __name__ =="__main__":
    te = ToolExecutor(registry=registry)

    print(te.execute("get_pod_logs", json.dumps({"namespace":"production","pod_name":"unknown"})))