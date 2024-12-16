import random
from src.base.trigger import TriggerModule
from src.utils import load_json_file


class Doubt(TriggerModule):
    """
    无须结合参考知识的模拟提问触发器
    2024/10/11
    """

    def load_templates(self) -> dict:
        return {
            '无须结合知识的问答数据': load_json_file("data/aug_data/triggers/doubt/无需结合知识的疑问.json")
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
        data = random.choice(getattr(self, 'templates').get('无须结合知识的问答数据'))
        return {
            'question': data.get('question'),
            'answer': data.get('answer'),
            'info': {},
            'label': '无须结合知识的问答数据'
        }
