import inspect
from typing import get_origin, get_args, Union
from types import UnionType
PYTHON_TO_JSON_TYPE = { str: "string", int: "integer", float: "number", bool: "boolean", list: "array", dict: "object", type(None): "null"}


def extract_function_metadata(func, debug: bool= False):

    result = {}

    # Extracting funciton name
    name = func.__name__
    doc = inspect.getdoc(func)

    result["name"] = name
    result["description"] = doc

    if debug:
        print(f"Name: {name} , Docu: {doc}")


    # Extracting Signature.
    signature = inspect.signature(func)
    if debug:
        print(f"Signature: {signature}")

    result["parameters"] = {}
    # Iterate through the parameters.
    for name, param_obj in signature.parameters.items():
        # Extract the each individual Arguments.
        if debug:
            print(f"*********name: {name} ************")
            print(f"param_obj: {type(param_obj)}")
            print(f"Annotation: {str(param_obj.annotation)}")
            print(f"Annotation: {param_obj.default is inspect.Parameter.empty}")
            print(f"kind: {param_obj.kind}")

        result["parameters"][name] = {}

        result["parameters"][name]["annotation"] = param_obj.annotation
        
        result["parameters"][name]["default"] = param_obj.default
        result["parameters"][name]["kind"] = param_obj.kind

    # Extract return argument.
    result["return_annotation"] = signature.return_annotation

    # Retun the dictionary.
    return result

def extract_required_parameters(metadata : dict) -> list[str]:
    result=[]
    for parameter, value in metadata['parameters'].items():
        if value['default'] is inspect.Parameter.empty:
            result.append(parameter)

    return result

def map_python_type(annotation) -> str:
    if annotation not in PYTHON_TO_JSON_TYPE:
        print("Raising the error...")
        raise TypeError("UnSupported Types.")

    return PYTHON_TO_JSON_TYPE[annotation]

def generate_list_type_schema(annotation):
    """Generate List type Schema"""

    origin = get_origin(annotation)
    args = get_args(annotation)

    if len(args) != 1:
        raise TypeError(f"List Schema generator requires exactly One element. Provided {args}")

    json_type = map_python_type(origin)

    result = {"type": json_type}
    result["items"] = generate_type_schema(args[0])
    
    return result

def generate_dict_type_schema(annotation):

    """Generates the Dictionary type schema."""
    origin = get_origin(annotation)
    args = get_args(annotation)

    #print(f"args: {args} Type: {type(args)}")

    if len(args) != 2:
        raise ValueError(f"Dictionay Schema reqiures 2 Argument . Provided {args}.")

    if args[0] is not str:
        raise TypeError(f"For Dictionary schema generator , We need the key to be string. But provided First argument was not a string.Provided: {type(args[0])}")

    json_type = map_python_type(origin)

    result = {"type": json_type}

    result["additionalProperties"] = generate_type_schema(args[1])

    return result

def generate_union_type_schema(annotation):
    """ Generates the Union type schema.."""
    args = get_args(annotation)


    result = {"anyOf": []}

    for element in args:
        result["anyOf"].append(generate_type_schema(element))

    return result

def generate_type_schema(annotation):

    # Base case
    if annotation in (list, dict):
        raise TypeError("List or dict provided without Arguments.")
    
    origin = get_origin(annotation)


    if not origin:
        mapped = map_python_type(annotation=annotation)
        return {"type": mapped}

    if origin is list:
        return generate_list_type_schema(annotation=annotation)

    if origin is dict:
        result = generate_dict_type_schema(annotation=annotation)
    
        return result

    if origin in (Union, UnionType):
        return generate_union_type_schema(annotation=annotation)

    # Unsupported annotation like set, tuple
    raise TypeError(f"Unsupported Annotation. {annotation!r}")


def generate_parameters_schema(metadata : dict) -> dict:

    #print(f"metadata: {metadata}")
    result = {}

    result['type'] = "object"
    
    result['properties'] = {}
    for name, value in metadata['parameters'].items():
        result['properties'][name] = generate_type_schema(value['annotation'])

    result['required'] = extract_required_parameters(metadata=metadata)
    result['additionalProperties'] = False
    return result

def generate_tool_schema(func) -> dict:
    """ Generates the Tool schema for the LLM."""
    result = {}

    result['type'] = 'function'

    metadata = extract_function_metadata(func)

    result['name'] = metadata['name']
    result['description'] = metadata['description']

    result['parameters'] = generate_parameters_schema(metadata=metadata)
    result['strict'] = False

    return result


if __name__ == "__main__":
    print(generate_tool_schema(get_pod_logs))
