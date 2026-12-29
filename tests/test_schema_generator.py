import inspect

from schema_generator import extract_function_metadata, map_python_type, generate_type_schema, extract_required_parameters, generate_tool_schema
from tools.tools import get_pod_logs, get_pod_status
from tools.tool_registry import ToolRegistry
import pytest



def test_extract_function_metadata():
    """
    metadata = extract_function_metadata(sample_tool)
    print(f"Metadata: ")
    assert metadata["name"] == "sample_tool"
    assert metadata["description"] == \"""Sample Kubernetes tool.\"""
    assert metadata["parameters"]["namespace"]["default"]== inspect.Parameter.empty
    assert metadata["parameters"]["limit"]["annotation"] == int
    assert metadata["parameters"]["limit"]["default"]== 100
    assert metadata["return_annotation"] == str"""

    assert map_python_type(str) == "string"
    assert map_python_type(int) == "integer"
    assert map_python_type(float) == "number"
    assert map_python_type(bool) == "boolean"
    assert map_python_type(list) == "array"
    assert map_python_type(dict) == "object"
    assert map_python_type(type(None)) == "null"

    #map_python_type(set)
    #map_python_type(inspect.Parameter.empty)


@pytest.mark.parametrize(
        "annotation, expected",
        [
            (
                int|str,
                {'anyOf' : [{'type': 'integer'}, {'type': 'string'}]}
            ),
            (
                str|None,
                {"anyOf": [{"type": "string"},{"type": "null"}]}
            )
        ]   
)
def tests_union_generates_scehma(annotation, expected):

    assert generate_type_schema(annotation=annotation) == expected


@pytest.mark.parametrize(
    "input",
    [
        (set, TypeError),
        (dict[int, str], TypeError),
        (dict[str], ValueError),
    ]
)
def test_invalid_annotations(input):
    with pytest.raises(input[1]):
        generate_type_schema(input[0])


def test_extract_required_parameter():

    assert(extract_required_parameters(extract_function_metadata(get_pod_logs))) == ["namespace", "pod_name"]


def test_generate_tool_schema():
    assert generate_tool_schema(get_pod_status) == {
        "type": "function",
        "name": "get_pod_status",
        "description": "Retrieve the status of pods in the kubernetes namespace.",
        "parameters": {
            "type": "object",
            "properties": {
                "namespace": {
                    "type": "string"
                }
            },
            "required": ["namespace"],
            "additionalProperties": False
        },
        "strict": False
    }

def test_registry_generation():
    registry1 = ToolRegistry()
    registry2 = ToolRegistry()

    @registry1.register
    def sample(namespace: str):
        pass

    assert len(registry1.get_tool_schemas())==1
    assert len(registry2.get_tool_schemas()) == 0

    with pytest.raises(KeyError):
        registry2.get(sample)