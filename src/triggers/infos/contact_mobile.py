import copy
import random
from src.utils import generate_china_mobile_number
from src.utils import load_json_file, concat_infos, compose_reply, encrypt_conversation, weight_choice
from src.base.triggers.info import InfoTriggerModule


class ContactMobile(InfoTriggerModule):
    """
    当前模块存储了联系电话仿真数据，及针对联系方式进行基于话术模版回复的功能
    """

    def load_corpus(self) -> dict:
        return {
            "联系电话语料": load_json_file("data/aug_data/triggers/infos/contact_mobile/corpus/联系电话语料.json"),
            "特殊联系电话": load_json_file("data/aug_data/triggers/infos/contact_mobile/corpus/特殊联系电话.json"),
            "虚假手机号": load_json_file("data/aug_data/triggers/infos/contact_mobile/corpus/虚假手机号语料.json")
        }

    def load_templates(self) -> dict:
        return {
            "联系电话回复话术模版": load_json_file("data/aug_data/triggers/infos/contact_mobile/templates/联系电话回复话术模版.json")
        }

    def set_info_name(self) -> str:
        return "联系方式"

    def gen_data(self, is_valid: bool = None) -> dict:
        if is_valid is None:
            corpus_type = random.choice(list(getattr(self, 'corpus').keys()))
            is_valid = True if corpus_type == '联系电话语料' else False
            
        if is_valid:
            corpus_type = '联系电话语料'
            sampled_data = generate_china_mobile_number()
            # 按照一定的概率判断手机号的形式
            item1, item2, item3 = sampled_data[:3], sampled_data[3:7], sampled_data[7:]
            corpus_name = weight_choice({'标准': 0.6, '空格': 0.15, '含横杠': 0.15, '含前缀': 0.1})
            if corpus_name == '标准':
                express_data = sampled_data
            elif corpus_name == '含横杠':
                express_data = item1 + '-' + item2 + '-' + item3
            elif corpus_name == '含前缀':
                express_data = weight_choice({'+86': 0.3, '+86 ': 0.4, '+86/': 0.1, '(+86)': 0.1, '(+86) ': 0.1}) + sampled_data
            elif corpus_name == '空格':
                express_data = item1 + ' ' + item2 + ' ' + item3
            corpus_type = corpus_type + '-' + corpus_name
        else:
            corpus_type = "虚假手机号"
            sampled_data = random.choice(getattr(self, 'corpus')[corpus_type])
            express_data = sampled_data
        return {
            'value': sampled_data,
            'express_data': express_data,
            'is_correct': True,
            'is_valid': is_valid,
            'type': corpus_type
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
        template = random.choice(getattr(self, 'templates')['联系电话回复话术模版'])
        is_valid = True
        if original_customer_info.get("联系方式", "") == "":
            is_valid = (True if random.random() < 0.7 else False) if not is_urgent else (True if urgent_trigger_label == 'true' else False)
            sampled_data = getattr(self, 'gen_data')(is_valid)
        elif isinstance(original_customer_info.get("联系方向", ""), dict) and \
                not original_customer_info.get("联系方式", {})['is_valid']:
            sampled_data = getattr(self, 'gen_data')(True)
        else:
            is_valid = (True if random.random() < 0.9 else False) if not is_urgent else (True if urgent_trigger_label == 'true' else False)
            sampled_data = getattr(self, 'gen_data')(is_valid)
        reply = compose_reply(template, **{'phone_number': sampled_data['express_data']})
        return {
            'question': reply,
            'answer': '感谢您提供的联系方式',
            'info': {getattr(self, 'info_name'): sampled_data},
            'label': str(is_valid).lower()
        }
