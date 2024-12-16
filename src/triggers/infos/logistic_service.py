import copy
import random
from src.utils import load_json_file, concat_infos, compose_reply, weight_choice
from src.base.triggers.info import InfoTriggerModule


class LogisticService(InfoTriggerModule):
    """
    当前模块对应存储了公司名称的仿真数据，及针对单一信息进行回复的功能
    """

    def load_corpus(self) -> dict:
        return {
            '供应链': load_json_file("data/aug_data/triggers/infos/logistic_service/corpus/供应链语料.json"),
            '冷链': load_json_file("data/aug_data/triggers/infos/logistic_service/corpus/冷链语料.json"),
            '国际': load_json_file("data/aug_data/triggers/infos/logistic_service/corpus/国际语料.json"),
            '整车': load_json_file("data/aug_data/triggers/infos/logistic_service/corpus/整车语料.json"),
            '大件': load_json_file("data/aug_data/triggers/infos/logistic_service/corpus/大件语料.json")
        }

    def load_templates(self) -> dict:
        return {
            '回复物流需求话术模版': load_json_file("data/aug_data/triggers/infos/logistic_service/templates/回复物流需求话术模板.json")
        }

    def gen_data(self, is_valid: bool = None, corpus_name: str = "") -> dict:
        if corpus_name == "":
            corpus_name = weight_choice({'供应链': 0.4, '冷链': 0.3, '国际': 0.1, '整车': 0.1, '大件': 0.1})
        sampled_data = random.choice(getattr(self, 'corpus')[corpus_name])
        return {
            'value': corpus_name,
            'express_data': sampled_data,
            'is_correct': True,
            'is_valid': True,
            'type': '特殊物流需求'
        }

    def set_info_name(self) -> str:
        return "特殊物流需求"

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
        template = random.choice(getattr(self, 'templates')['回复物流需求话术模版'])
        if is_urgent:
            sampled_data = getattr(self, 'gen_data')(corpus_name=urgent_trigger_label)
        else:
            sampled_data = getattr(self, 'gen_data')()
        reply = compose_reply(template, **{'logistic_service': sampled_data['express_data']})
        return {
            "question": reply,
            "answer": "我们能提供该服务。",
            "info": {getattr(self, 'info_name'): sampled_data},
            "label": sampled_data.get("value")
        }
