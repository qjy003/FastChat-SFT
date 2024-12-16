import copy
from src.utils import get_collect_info
from src.utils import get_system_info
from src.utils import get_customer_info
from src.utils import get_last_user_reply
from src.utils import compose_prompt
from src.utils import get_info_check_laws
from src.base.think import ThinkModule


class TmpCollectInfo(ThinkModule):
    """
    收集客户最新反馈内容包含的信息
    """

    def initialize_prompt(self) -> str:
        return """#任务
作为一个专业的信息提取器，请从下面的最新回复当中提取{collect_info}这{collect_info_num}项信息，以字典的形式返回结果，且必须只包含data字段，且data字段对应的值也是一个字典.
#最新回复
{conversation_history}"""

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
        updated_customer_info = copy.deepcopy(
            {k: v.get("value") if isinstance(v, dict) else v for k, v in updated_customer_info.items()})
        added_customer_info_key_vals = {k: v.get('value') if isinstance(v, dict) else v for k, v in added_customer_info.items()}
        for k, v in updated_customer_info.items():
            if v != original_customer_info.get(k):
                pass
        collect_info, collect_info_num = get_collect_info(original_customer_info)
        system_info_str = get_system_info(get_customer_info(initialized_customer_info))
        newest_reply = get_last_user_reply(messages)
        prompt = compose_prompt(getattr(self, "prompt"), **{'collect_info': collect_info,
                                                            'collect_info_num': collect_info_num,
                                                            'system_info': system_info_str,
                                                            'conversation_history': newest_reply,
                                                            'info_check_laws': get_info_check_laws()})
        label = ",".join(sorted([k for k, v in added_customer_info.items() if v != "" and v.get('is_correct')]))
        if is_urgent and label != urgent_think_label:
            raise ValueError(f"紧急状态下，实际产出的结果{label}与期望结果{urgent_think_label}不一致.")
        return {"prompt": prompt,
                "prompt_result": {"data": added_customer_info_key_vals},
                "variables": {'collect_info': collect_info,
                              'collect_info_num': collect_info_num,
                              'system_info': system_info_str,
                              'conversation_history': newest_reply,
                              'info_check_laws': get_info_check_laws()},
                "label": label}
