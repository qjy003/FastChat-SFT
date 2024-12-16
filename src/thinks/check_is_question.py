import random
from src.base.think import ThinkModule
from src.utils import compose_prompt, get_conversation_history


class CheckIsQuestion(ThinkModule):
    """检验当前客户的回复内容是否为需要参考知识库进行回复的问题
    """
    def initialize_prompt(self) -> str:
        return """
#输出结果格式
{{
    "is_question":""
}}
#任务
作为专业的问题判断装置，请根据对话历史及User的最新回复来判断User当前是否在询问需要结合专业知识进行回复的问题，若是则将is_question字段的取值设为1，否则将is_question字段的取值设为0。
#User的最新回复
{newest_reply}
#对话历史
{original_conversation_history}
"""

    def gen_results(self, 
                    original_chat_stage: str, 
                    trigger: str, 
                    original_customer_info: dict, 
                    updated_customer_info: dict,
                    added_customer_info: dict,
                    messages: list, 
                    initialized_customer_info: dict, 
                    salesperson_name: str,
                    is_urgent: bool,
                    urgent_think_label: str,
                    external_info: dict) -> dict:
        conversation_history = get_conversation_history(messages, salesperson_name)
        newest_reply = messages[-1]['content'] if len(messages) > 0 else ""
        prompt = compose_prompt(getattr(self, 'prompt'), **{"original_conversation_history": conversation_history,
                                                            "newest_reply":newest_reply})
        if trigger in ["question", "sale_question"]:
            label = random.choice(['q1', 'q2'])
            result = 1
        elif trigger == 'doubt':
            result = 0
            label = 2
        else:
            result = 0
            label = 0
        if is_urgent and str(urgent_think_label)[0] != str(label)[0]:
            raise ValueError(f"紧急状态下，实际产出的结果{str(label)[0]}与期望结果{str(urgent_think_label)[0]}不一致.")
        return {
            "prompt": prompt,
            "prompt_result": {"is_question": result},
            "variables": {"original_conversation_history": conversation_history,
                          "newest_reply": newest_reply},
            "label": str(label)
        }