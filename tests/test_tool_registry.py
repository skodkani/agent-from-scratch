import pytest

from tools.tool_registry import ToolRegistry

def test_registry_normal_decorator():
    register = ToolRegistry()

    @register.register
    def sample_tool():
        pass

    assert register.get("sample_tool") is sample_tool
    assert register.get_metadata("sample_tool").func is sample_tool
    assert register.get_metadata("sample_tool").idempotent is False
    assert register.get_metadata("sample_tool").func() == None

def test_registry_parameterized_decorator():
    register = ToolRegistry()

    @register.register(idempotent=True)
    def sample_tool():
        pass

    assert register.get("sample_tool") is sample_tool
    assert register.get_metadata("sample_tool").func is sample_tool
    assert register.get_metadata("sample_tool").idempotent is True
    assert register.get_metadata("sample_tool").func() == None

def test_registry_invalid_metadata():
    register = ToolRegistry()

    with pytest.raises(TypeError):
        @register.register(idempotent="True")
        def sample_tool():
            pass