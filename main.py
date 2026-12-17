from llm import OpenAIClient
from tools import TOOLS, TOOL_REGISTRY
from tool_executor import ToolExecutor
import json
from dotenv import load_dotenv
import os
import sys

from agent import Agent


load_dotenv()

llm = OpenAIClient()
tool_executor = ToolExecutor(registry=TOOL_REGISTRY)

try:
    MAX_ATTEMPT = int(os.getenv("MAX_ATTEMPT", "10"))

    agent = Agent(llm=llm, tool_exec=tool_executor, tools=TOOLS, max_attempts=MAX_ATTEMPT)
except ValueError as e:
    print(f"Agent Didnt initialize: {e}")
    sys.exit(1)

try:
    result = agent.run("List all the pods in the production namespace and get the logs for all the failed pods")
except RuntimeError as e:
    print(f"Agent execution Failed : {e}")
else:
    print(result) 
#print("Executing the LLM.......")
