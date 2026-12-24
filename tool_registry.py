from schema_generator import generate_tool_schema
class ToolRegistry:
    def __init__(self):
        self._registry={}
    
    def register(self, func):
        """
        Registring the function into the tool registry.
        """
        name = func.__name__
        if name in self._registry:
            raise ValueError(f"Tool {name} is already registered.")
        
        self._registry[name] = func
        
        return func

    def get(self, name: str):
        return self._registry[name]

    def get_tool_schemas(self):
        result = []
        for _, func_obj in self._registry.items():
            result.append(generate_tool_schema(func_obj))

        return result


