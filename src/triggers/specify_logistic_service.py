import copy
import random
from src.utils import load_json_file, concat_infos, compose_reply
from src.base.trigger import TriggerModule


class SpecifyLogisticSerVice(TriggerModule):
    """
    当前模块被触发时，代表客户明确是否需要特殊物流需求
    """
    def load_templates(self) -> dict:
        return {
            "表明需要特殊物流需求的话术": load_json_file('data/aug_data/triggers/specify_logistic_service/templates/表明需要特殊物流需求的话术.json')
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

        reply = random.choice(getattr(self, 'templates')['表明需要特殊物流需求的话术'])
        return {
            'question': reply,
            'answer': "好的，您的需求已经记录下来了。",
            'label': "表明需要特殊物流需求的话术",
            'info': {}
        }