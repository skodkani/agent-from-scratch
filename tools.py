from tool_registry import ToolRegistry

GET_POD_STATUS_TOOL = {
    "type": "function",
    "name": "get_pod_status",
    "description": "Retrieve the status of pods in the kubernetes namespace.",
    "parameters": {
        "type": "object",
        "properties": {
            "namespace": {
                "type" : "string",
            }
        },
        "required": ["namespace"],
        "additionalProperties": False,
    },
    "strict": True
}

GET_POD_LOGS_TOOL = {
    "type": "function",
    "name": "get_pod_logs",
    "description": "Retrieve the logs for the specified pod in the specified name space.",
    "parameters": {
        "type": "object",
        "properties": {
            "namespace": {
                "type" : "string",
            },
            "pod_name": {
                "type" : "string",
            }
        },
        "required": ["namespace", "pod_name"],
        "additionalProperties": False,
    },
    "strict": True
}

TOOLS = [GET_POD_STATUS_TOOL, GET_POD_LOGS_TOOL]

POD_LIST = [
    {
        "name": "api-gateway",
        "status": "Running",
    },
    {
        "name": "auth-service",
        "status": "CrashLoopBackOff",
    },
    {
        "name": "booking-service",
        "status": "CrashLoopBackOff",
    },
]

POD_LOGS = {
    "auth-service": "PostgreSQL connection refused",
    "booking-service": "Missing database configuration",
}

registry = ToolRegistry()

@registry.register
def get_pod_status(namespace : str) -> dict:
    """
    Retrieve the status of pods in the kubernetes namespace.
    """
    return {
        "namespace": namespace,
        "pods": POD_LIST,
    }

@registry.register
def get_pod_logs(namespace: str, pod_name: str) -> dict:
    """
    Retrieve the logs for the specified pod in the specified name space.
    """

    if pod_name not in POD_LOGS:
        raise ValueError(f"Pod {pod_name} not found..")

    print(f"namespace: {namespace}, pod_name: {pod_name}")
    return {
        "namespace": namespace,
        "pod_name": pod_name,
        "logs": [POD_LOGS.get(pod_name)]
    }
    
if __name__ == "__main__":
    print(TOOL_REGISTRY)
