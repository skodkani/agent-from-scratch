class ToolError(Exception):
    pass

class PermanentToolError(ToolError):
    pass

class ToolNotFoundError(PermissionError):
    pass