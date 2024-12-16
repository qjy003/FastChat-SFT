import random
from src.utils import load_json_file, compose_reply
from src.base.triggers.multi_info import MultiInfoTriggerModule


class MultiInfo(MultiInfoTriggerModule):

    def load_templates(self) -> dict:
        return {
            "多条信息回复话术模版": load_json_file('data/aug_data/triggers/multi_info/templates/多条信息回复话术模版.json')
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
        lack_infos = [k for k, v in original_customer_info.items() if v == "" and k != '特殊物流需求']
        invalid_infos = [k for k, v in original_customer_info.items() if v != "" and not v['is_valid'] and k != '特殊物流需求']

        template = random.choice(getattr(self, 'templates')['多条信息回复话术模版'])
        if not is_urgent:
            if len(invalid_infos) > 0:
                sampled_infos = random.sample(invalid_infos, random.choice(list(range(1, len(invalid_infos) + 1))))
                sampled_info_values = {k: getattr(self, 'info_modules').get(k).gen_data(is_valid=True) for k in
                                       sampled_infos}
            elif len(lack_infos) > 0:
                sampled_infos = random.sample(lack_infos, random.choice(list(range(1, len(lack_infos) + 1))))
                sampled_info_values = {k: getattr(self, 'info_modules').get(k).gen_data(is_valid=(True if
                                                                                                  random.random() < 0.7 else False))
                                       for k in sampled_infos}
        else:
            # 紧急输出数据的模式
            info_values = urgent_trigger_label.split("-")
            sampled_info_values = {
                info_value.split(",")[0]: getattr(self, 'info_modules').get(info_value.split(",")[0]).gen_data(
                    True if info_value.split(",")[1].lower() == 'true' else False) for info_value in info_values}

        connectors = [" ", ",", "，", ";", "、",""]
        reply = compose_reply(template,
                              **{'info_values': random.choice(connectors).join(
                                  [v['express_data'] for v in sampled_info_values.values()])})
        return {
            'question': reply,
            'answer': "",
            'label': "-".join([f"{k},{str(v.get('is_valid'))}" for k, v in sampled_info_values.items()]),
            'info': sampled_info_values
        }
