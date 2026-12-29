from llm import OpenAIClient
from tools.tools import registry
from tools.tool_executor import ToolExecutor
from dotenv import load_dotenv
import os
import sys

from agent import Agent
import logging


load_dotenv()

llm = OpenAIClient()

tool_executor = ToolExecutor(registry=registry)

try:
    MAX_ATTEMPT = int(os.getenv("MAX_ATTEMPT", "10"))

    agent = Agent(llm=llm, tool_exec=tool_executor, tools=registry.get_tool_schemas(), max_attempts=MAX_ATTEMPT)
except Exception as e:
    logging.exception(f"Agent Initilization failed.{e}")
    sys.exit(1)

try:
    result = agent.run("List all the pods in the production namespace and get the logs for all the failed pods")
except RuntimeError as e:
    print(f"Agent execution Failed : {e}")
else:
    print(result) 
#print("Executing the LLM.......")
