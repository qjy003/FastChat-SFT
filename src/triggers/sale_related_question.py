import copy
import random
from src.utils import load_json_file, concat_infos, compose_reply
from src.base.trigger import TriggerModule


class SaleQuestion(TriggerModule):
    """销售问题类

    Args:
        TriggerModule (_type_): 触发器模块类
    """
    def load_templates(self):
        return {
            "问题询问话术模版": load_json_file("data/aug_data/external/销售问答数据_置信版.json")
        } 
        
    def gen_QA(self, 
               trigger_modules, 
               original_chat_stage, 
               original_customer_info, 
               messages, 
               initialized_customer_info, 
               salesperson_name,
               is_urgent: bool,
               urgent_trigger_label: str,
               external_info):
        sampled_data = random.choice(getattr(self, 'templates')['问题询问话术模版'])
        return {
            'question': sampled_data.get('question'),
            'answer': {'answer': sampled_data.get('answer'), 'knowledge': sampled_data.get('knowledge')},
            'info': {},
            'label': '问题询问话术模版'
        }
