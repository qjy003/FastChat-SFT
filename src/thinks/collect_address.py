import copy
from src.base.think import ThinkModule
from src.utils import get_info_check_laws
from src.utils import get_collect_info, get_system_info, get_conversation_history, compose_prompt


class CollectAddress(ThinkModule):
    """
    收集客户的地址数据的思考模块，该模块在被其配置的所有对话阶段当中都会执行，模块执行输出符合当前对话
    的提示词内容，以及大模型期望的输出结果

            # 角色
你对于中国行政单位划分非常了解，对于对话中的地址信息十分了解。

# 任务
在京东物流客服人员与客户的交流中，客户发货地址的收集十分关键。
你需要根据客户和客服人员的对话内容，提取出客户的发货地址, 并充分利用上下文(例如公司名称中的地址信息、对话中提及的历史地址)，有效地提取出从省市精确到街道的发货地地址，如果客户提供了多个地址，只提取最后一个地址。
直接返回一个如下所示的字典格式的数据:
{{"reason": 分析所提取地址信息的过程, "address": 所提取的地址信息}}
参照以下示例：

# 对话历史
assistant: 请问您的公司名称是什么？
user: "重庆冰糖有限公司"
# 返回内容
{{
    "reason": "虽然用户没有提及地址信息，但是根据公司名称，发货地址很可能能在重庆。虽然不够精确，但已经是目前能提取到的发货地址信息了。",
    "address": "重庆"
}}

# 对话历史
user: "广东深圳发到海淀区"
assistant: "您需要提供更详细的信息，方便我们确定营业部"
user: "深圳市南山区丽水路2239号"
# 返回内容
{{
    "reason": "客户先提起广东深圳，又补充了深圳市南山区丽水路2239号，按照相关行政单位划分进行组合，发货地址应该是广东省深圳市南山区丽水路2239号。",
    "address": "广东省深圳市南山区丽水路2239号"
}}

# 对话历史

# 返回内容
{{
    "reason": "对话历史为空，无法提取发货地址",
    "address": ""
}}

# 对话历史
assistant: "地址是北京市海淀区学院路37号吗？"
user: "双清路30号"
# 返回内容
{{
    "reason": "客户虽然看上去提供了一个全新的地址，但是参照之前的地址信息，只对更小的相关行政单位做出了修改，因此更新后的发货地址应该是北京市海淀区双清路30号。",
    "address": "北京市海淀区双清路30号"
}}


# 对话历史
{conversation_history}
# 返回内容
    """

    def initialize_prompt(self) -> str:
        return """
#输出结果格式
{{
    "address":""
}}
#任务
作为一个专业的地址提取器，请你对话历史当中提取出User的发货地址信息并作为address字段的取值.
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
        conversation_history = get_conversation_history(messages, salesperson_name)
        prompt = compose_prompt(getattr(self, 'prompt'), **{"conversation_history": conversation_history})
        if initialized_customer_info.get("发货地地址", "") == "" or \
                initialized_customer_info.get("发货地地址")["value"] != updated_customer_info.get("发货地地址")['value']:
            address = updated_customer_info.get("发货地地址")["value"] if \
                isinstance(updated_customer_info.get("发货地地址"), dict) else ""
        else:
            address = ""
        label = "空" if address == "" else "非空"
        if is_urgent and urgent_think_label != label:
            raise ValueError(f"紧急状态下，实际产出的结果{label}与期望结果{urgent_think_label}不一致.")
        return {"prompt": prompt,
                "prompt_result": {"address": address},
                "variables": {"conversation_history": conversation_history},
                "label": label
                }
