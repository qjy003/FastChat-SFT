import random
from src.utils import load_json_file
from src.base.trigger import TriggerModule


class PositiveResponse(TriggerModule):
    """正向反馈回应触发器类

    Args:
        TriggerModule (_type_): 触发器模块父类
    """
    def load_templates(self) -> dict:
        return {
            "正面反馈": load_json_file("data/aug_data/triggers/positive_response/正面反馈.json")
        }
    
    def gen_QA(self, 
               trigger_modules: dict, 
               original_chat_stage: str, 
               original_customer_info: dict, 
               messages: list, 
               initialized_customer_info: dict, 
               salesperson_name: str,
               is_urgent: bool,
               urgent_trigger_label: str,
               external_info: dict) -> dict:
        sampled_data = random.choice(getattr(self, 'templates')['正面反馈'])
        return {
            'question': sampled_data.get('query'),
            'answer': sampled_data.get('answer'),
            'label': '正面反馈',
            'info': {}
        }