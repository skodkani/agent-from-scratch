from schema_generator import generate_tool_schema
from tools.tool_metadata import ToolMetadata

class ToolRegistry:
    def __init__(self):
        self._registry:dict[str, ToolMetadata]={}
    
    def register(self, func=None, *, idempotent: bool=False):

        def decorator(func):            
            name = func.__name__

            if name in self._registry:
                raise ValueError(f"Tool {name} is already registered.")

            tm = ToolMetadata(func = func, idempotent=idempotent)
            self._registry[name] = tm

            return func
        
        if func is None:
            return decorator

        return decorator(func)

    def get(self, name: str):
        return self._registry[name].func

    def get_metadata(self, name: str)-> ToolMetadata:
        return self._registry[name]
    
    def get_tool_schemas(self):
        result = []
        for tool_metadata in self._registry.values():
            result.append(generate_tool_schema(tool_metadata.func))

        return result


