import copy
import random
from src.utils import load_json_file, concat_infos, compose_reply
from src.base.trigger import TriggerModule


class GiveFixedInfo(TriggerModule):
    """
    当前模块被触发时，会直接给出需修改信息及对应修改后的值
    """

    def load_templates(self) -> dict:
        """
        导入话术模版数据

        Returns:
            话术模版数据
        """
        return {
            "单条信息修改": load_json_file("data/aug_data/triggers/give_fixed_info/templates/单条信息修改.json"),
            "多条信息修改": load_json_file("data/aug_data/triggers/give_fixed_info/templates/多条信息批量修改.json")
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
        customer_info = copy.deepcopy(original_customer_info)
        # 找出当前已经回复的所有信息
        answered_infos = [k for k, v in customer_info.items() if v != ""]
        # 随机选择随机数量的信息
        if external_info.get('is_urgent', False) and \
                external_info.get('module_type') == 'reply' and \
                external_info.get('module_name') == 'fix_info' and \
                'fixed_info' in external_info.get('module_label') and not is_urgent:
            i = external_info.get('module_type').rfind("_")
            fixed_infos = external_info.get('module_type')[i + 1:].split(",")
        elif not is_urgent:
            fixed_infos = random.sample(answered_infos, random.choice(list(range(1, len(answered_infos)))))
        else:
            fixed_infos = [v.split('_')[0] for v in urgent_trigger_label.split(",")] if urgent_trigger_label != "" else []
            is_valids = [v.split('_')[1] for v in urgent_trigger_label.split(",")] if urgent_trigger_label != "" else []
        # 获取待修改信息对应的修改后的值
        fixed_answers = {}
        multi_info_module = trigger_modules.get('multi_info')
        for i, k in enumerate(fixed_infos):
            for info_model in multi_info_module.info_modules.values():
                if info_model.info_name == k:
                    if is_urgent:
                        fixed_info_data = info_model.gen_data(False if is_valids[i] == '0' else True)
                    else:
                        fixed_info_data = info_model.gen_data()
                    while fixed_info_data.get('value') == customer_info.get(k):
                        fixed_info_data = info_model.gen_data()
                    fixed_answers[k] = fixed_info_data
                    break
        concated_info = concat_infos([v['express_data'] for v in fixed_answers.values()])
        if len(fixed_answers) == 1:
            map_new_info_name = {'公司名称': ['公司名称', '公司', '公司名', '我司', '我公司'],
                                 '发货地地址': ['地址', '发货地址', '发货地', '发货地地址', '住址'],
                                 '联系方式': ['联系方式', '电话', '手机号', '手机', '号码'],
                                 '联系人': ['联系人', '对接人', '负责人']}
            info_name = list(fixed_answers.keys())[0]
            reply = compose_reply(random.choice(getattr(self, 'templates').get("单条信息修改")),
                                  **{"info_name": random.choice(map_new_info_name.get(info_name, [info_name])),
                                     "info_value": concated_info})
        else:
            reply = compose_reply(random.choice(getattr(self, 'templates')
                                                .get("多条信息修改")), **{"info_value": concated_info})
        customer_info.update(fixed_answers)
        return {
            "question": reply,
            "answer": "",
            "label": ",".join([f"{k}_{1 if v['is_valid'] else 0}" for k, v in fixed_answers.items()]),
            "info": fixed_answers
        }
