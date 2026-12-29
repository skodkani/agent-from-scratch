import pytest

from tools.tool_metadata import ToolMetadata
from dataclasses import FrozenInstanceError

def sample_tool():
        print("Executing the sample tool fuc..")


def test_tool_metadata():

    tm = ToolMetadata(func=sample_tool, idempotent=True)

    assert tm.func is sample_tool
    assert tm.idempotent is True

@pytest.mark.parametrize(
        ("input" , "error" ),
        [
            (
                (100, True),
                TypeError
            ),
            (
                (sample_tool, 100),
                TypeError
            ),
            (
                (sample_tool, "False"),
                TypeError
            ),
        ]
)
def test_tool_metadata_failure_input(input, error):

      with pytest.raises(error):
            ToolMetadata(*input)

def test_tool_metadata_immutable():
      tm = ToolMetadata(sample_tool, True)

      with pytest.raises(FrozenInstanceError):
            tm.idempotent= False