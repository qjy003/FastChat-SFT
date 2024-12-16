from typing import Any
from src.utils import trim_string
from src.utils import output_json_data
from src.base.llms.request import RequestModule

class RenderAnswer(RequestModule):
    """润色答案
    """
    def initialize_prompt(self) -> str:
        return """
    # 输出结果格式
    {{ 
        "result":""
    }}
    作为一个专业的客服机器人，请你针对用户的问题，结合参考知识来生成合理的回复，回复的内容作为result字段的取值。
    # 用户的问题
    {customer_question}
    # 参考知识
    {knowledge}
    """
    
    def process_inference_results(self, inference_results: Any) -> Any:
        """二次处理大模型执行所返回的结果处理后的结果作为最终返回结果

        Args:
            inference_results (Any): 大模型执行所返回的原始结果

        Returns:
            Any: 二次处理之后的返回结果
        """
        json_results_str = trim_string(inference_results)
        json_results = output_json_data(json_results_str)
        return json_results