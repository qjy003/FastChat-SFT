import copy
from src.base.think import ThinkModule
from src.utils import get_customer_info, get_information
from src.utils import get_info_check_laws
from src.utils import get_collect_info, get_system_info, get_conversation_history, compose_prompt


class CollectInfo(ThinkModule):
    """
    信息收集思考模块，该模块在被其配置的所有对话阶段当中都会执行，模块执行输出符合当前对话
    的提示词内容，以及大模型期望的输出结果

            #角色
你是京东物流的资深营销专家，你能够清晰地理解文本中隐晦的客户信息，包括{collect_info}这{collect_info_num}项信息。

#输入
我们会提供用3个等号(===)包围的完整的对话内容

#任务
1. 你必须认真遵守注意事项当中的内容，以字典的形式返回结果，且必须只包含data字段，且data字段对应的值也是一个字典.
2. 你首先需要在data字段对应的字典内添加{collect_info}这{collect_info_num}个字段，且先将每个字段对应的值设置为空字符串。
3. 注意User若只是表示某项信息出现错误，但未给出具体的信息时，将相应的字段记为空字符串。
{info_check_laws}


#注意事项
仅根据对话历史当中3个等号(===)包裹的完整对话内容来获取User提供的关于{collect_info}这{collect_info_num}项信息的值，还要充分利用User提供的"补充信息"部分的内容补全要收集的{collect_info_num}项信息。保存在data字段。
注意，你需要收集的信息项名称，分别为{collect_info}
注意，从User输入中提供的该项信息，没有提供的话则值为'',不要填写其它值。
注意，不要扩充字段的数量，只返回这{collect_info_num}项基本信息的键值。
注意，User提供的信息可能不属于要收集的{collect_info_num}项信息范围，要注意判断。
注意，一定要输出data字段，且data字段当中一定要包含{collect_info}这{collect_info_num}个字段，不可为空
注意，仅能使用3个等号(===)包裹的内容来进行分析生成data字段的内容，不能使用其它的信息

#对话历史
===
{system_info}
{conversation_history}
===

#任务
1. 你必须认真遵守注意事项当中的内容，以字典的形式返回结果，且必须只包含data字段，且data字段对应的值也是一个字典.
2. 你首先需要在data字段对应的字典内添加{collect_info}这{collect_info_num}个字段，且先将每个字段对应的值设置为空字符串。
3. 注意User若只是表示某项信息出现错误，但未给出具体的信息时，将相应的字段记为空字符串。
{info_check_laws}
    """

    def initialize_prompt(self) -> str:
        return """
#任务
作为一个专业的信息提取器，请从对话历史当中提取{collect_info}这{collect_info_num}项信息，以字典的形式返回结果，且必须只包含data字段，且data字段对应的值也是一个字典.
{system_info}
#对话历史
{conversation_history}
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
        original_customer_info = copy.deepcopy(
            {k: v.get("value") if isinstance(v, dict) else v for k, v in original_customer_info.items()})
        updated_customer_info = copy.deepcopy({k: '' for k, v in original_customer_info.items()})
        # 全文对话提取信息
        for message in messages:
            if message.get('role', '') == 'customer':
                for item in original_customer_info.keys():
                    if message['customer_info'].get(item) == '':
                        continue
                    if message['customer_info'].get(item, {}).get('value', '') == '':
                        continue
                    value = message['customer_info'].get(item, {}).get('value', '')
                    if item != '特殊物流需求':
                        updated_customer_info[item] = value if message['customer_info'].get(item, {}).get('express_data', '') in message.get('content') and message['customer_info'].get(item, {}).get('express_data', '') != '' else updated_customer_info[item]
                    else:
                        if message.get('trigger') == 'logistic_service':
                            updated_customer_info[item] = value
        collect_info, collect_info_num = get_collect_info(original_customer_info)
        # system_info_str = get_system_info(get_customer_info(initialized_customer_info))
        system_info_str = get_information(get_customer_info(initialized_customer_info))
        conversation_history = get_conversation_history(messages, salesperson_name)
        prompt = compose_prompt(getattr(self, "prompt"), **{'collect_info': collect_info,
                                                            'collect_info_num': collect_info_num,
                                                            'system_info': system_info_str,
                                                            'conversation_history': conversation_history,
                                                            'info_check_laws': get_info_check_laws()})
        label = ",".join(sorted([k for k, v in updated_customer_info.items() if v != ""]))
        if is_urgent and label != urgent_think_label:
            raise ValueError(f"紧急状态下，实际产出的结果{label}与期望结果{urgent_think_label}不一致.")
        return {"prompt": prompt,
                "prompt_result": {"data": updated_customer_info},
                "variables": {'collect_info': collect_info,
                              'collect_info_num': collect_info_num,
                              'system_info': system_info_str,
                              'conversation_history': conversation_history,
                              'info_check_laws': get_info_check_laws()},
                "label": label}
