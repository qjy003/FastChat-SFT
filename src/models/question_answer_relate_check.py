from typing import Any
from src.utils import trim_string
from src.utils import output_json_data
from src.base.llms.request import RequestModule



class QuestionAnswerRelateCheck(RequestModule):
    
    def initialize_prompt(self)->str:
        return """
    # 输出结果格式
    {{
        "result":""
    }}
    你需要严格遵守输出结果的格式输出结果，并作为一个专业的客户问题和参考知识相关性判别器，请你判断客户问题{customer_question}与参考知识{knowledge}的相关度，若相关则result字段赋值为True，否则赋值为False。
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