from dotenv import load_dotenv
import os
from openai import OpenAI
from openai.types.responses.response_output_message import ResponseOutputMessage

from abc import ABC, abstractmethod

## Load the Environment variable
load_dotenv()


class LLMClient(ABC):

    @abstractmethod
    def generate(self, prompt: str | list, tools: list[dict] | None = None, previous_response_id: str | None = None):
        pass

    @abstractmethod
    def extract_text(self, response):
        pass


    @abstractmethod
    def extract_tools_calls(self, response):
        pass

class OpenAIClient(LLMClient):
    
    def __init__(self):
        # API Key
        self._api_key = os.getenv('OPENAI_API_KEY')
        # Model
        self._model = os.getenv('OPENAI_MODEL')
        # OpenAI 
        self._client = OpenAI()

    @property
    def model(self):
        return self._model

    @model.setter
    def model(self, m: str):
        self._model = m
    
    def __str__(self):
        return f"Model: {self.model}"

    def generate(self, prompt: str| list, tools: list[dict] | None = None, previous_response_id: str | None = None):
        argument = {"model": self._model, "input" : prompt}

        if tools:
            argument["tools"] = tools

        if previous_response_id:
            argument["previous_response_id"] = previous_response_id

        response = self._client.responses.create(**argument)

        return response

    def extract_tools_calls(self, response) -> list[dict]:
        tools_call = []

        for output in response.output:
            if output.type == "function_call":
                tool_call = {}
                tool_call['name'] = output.name
                tool_call['arguments'] = output.arguments
                tool_call['call_id'] = output.call_id
                tools_call.append(tool_call)


        return tools_call
            
    def extract_text(self, response):
        text_parts = []

        for output in response.output:
            if output.type== "message":
                for content in output.content:
                    if content.type == "output_text":
                        text_parts.append(content.text)

        return "".join(text_parts)

if __name__ == '__main__':
    llm = OpenAIClient()
    response = llm.generate("Get the current pod statuses in the production namespace.", )
    print(llm.extract_text(response=response))