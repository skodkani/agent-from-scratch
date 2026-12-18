import json
import inspect
from tool_registry import ToolRegistry
from tools import registry

class ToolExecutor:
    def __init__(self, registry: ToolRegistry):
        self.registry = registry

    def execute(self, name: str, arguments: str):
        # Json Deserialization
        try:
            arguments = json.loads(arguments)
        except json.JSONDecodeError as e:
            # Json Decode failure
            return {"success": False, "error": "Json Decode Error."}

        ## Argument passed not a dictionary
        if not (isinstance(arguments, dict)):
            return {"success": False, "error": "Structure Error: Passed in argument is not a dictionary"}

        ## Get the function object
        try:
            func = self.registry.get(name)
        except KeyError as e:
            # Fuction name is not in the tool registry
            return {"success": False, "error": f"Unknown_tool {name}"}

        ## Check if the passed in tool arguments are defined in the function.
        # Bind help us to check that
        signature = inspect.signature(func)
        try:
            bound = signature.bind(**arguments)
        except TypeError as e:
            ## Arguments passed are not correct.
            return {"success": False, "error": f"Argument passed are not right {str(e)}"}

        # Check for the type of the argument passed from LLM is correct or not.
        # Signature object has the parameters and it annotations.
        # Binding object has hte parameter and the value passed.
        for key, value in bound.arguments.items():


            expected_type = signature.parameters[key].annotation

            ## if the annotation is not defined in the function skip checking the type of the parameter
            if expected_type is inspect.Parameter.empty:
                continue

            if type(value) is not expected_type:
                return {"success": False, "error": f"Parameter \'{key}\' expects {expected_type.__name__} but received {type(value).__name__}"}
        
        try:
            print(f"Executing the func {func} Argument: {arguments}")
            output = func(**arguments)
        except  Exception as e:
            return {"success": False, "error": f"Function Error: {str(e)}"}
        else:
            return {"success" : True, "result": output}


if __name__ =="__main__":
    te = ToolExecutor(registry=registry)

    print(te.execute("get_pod_logs", json.dumps({"namespace":"production","pod_name":"unknown"})))