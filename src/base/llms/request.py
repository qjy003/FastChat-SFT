from typing import Any
from src.base.llms.send import RequestModule
from src.utils import trim_string, output_json_data


class RequestLLM(RequestModule):
    
    def initialize_prompt(self) -> str:
        return """{prompt}"""
    
    def process_inference_results(self, inference_results: Any) -> Any:
        json_results_str = trim_string(inference_results)
        json_results = output_json_data(json_results_str)
        return json_results