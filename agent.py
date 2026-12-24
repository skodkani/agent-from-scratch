from llm import LLMClient
from tool_executor import ToolExecutor
import json
import asyncio

class Agent:

    def __init__(self,llm: LLMClient, tool_exec: ToolExecutor, tools, max_attempts):
        self.llm=llm
        self.tool_exec=tool_exec
        self.tools=tools
        if max_attempts < 0:
            raise ValueError("Should be greater than zero...")
        self.max_attempts=max_attempts
        
        
    def run(self, prompt: str) -> str:    
        response = self.llm.generate(prompt=prompt, tools=self.tools)


        for attempt in range(1, self.max_attempts+1):

            print(f"Agent Iteration: {attempt}/{self.max_attempts}")
            #print(f"LLM Response: {response.status}")
            if response.status != "completed":
                break

            tools_output = []

            func_call = self.llm.extract_tools_calls(response=response)

            if not func_call:
                break

            results = asyncio.run(self.tool_exec.execute_many(func_call))

            #print(f"Output of the function xall {results}")
            for result in results:
                call_id = result.pop("call_id")
                output = {"type": "function_call_output", "call_id": call_id}
                output['output'] = json.dumps(result)

                tools_output.append(output)

            response = self.llm.generate(prompt=tools_output, tools=self.tools, previous_response_id=response.id)


        #print(response.model_dump_json(indent=2))
        if response.status != "completed":
            raise RuntimeError(
                f"LLM Response unsuccessful: {response.status}"
            )
        elif self.llm.extract_tools_calls(response=response):
            raise RuntimeError(
                f"Maximum Attempt reached: {self.max_attempts}"
            )
        else:
            return self.llm.extract_text(response=response)