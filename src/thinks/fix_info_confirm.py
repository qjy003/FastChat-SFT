import copy
from src.base.think import ThinkModule
from src.utils import get_info_check_laws
from src.utils import get_collect_info, get_system_info, get_conversation_history, compose_prompt


class FixInfoConfirm(ThinkModule):
    """
    识别客户是否还有其它信息需要修改的思考模块，该模块在被其配置的所有对话阶段当中都会执行，模块执行输出符合当前对话
    的提示词内容，以及大模型期望的输出结果

            #角色
你是一个专业的User回复结果分析与判断的机器人，能够准确地判断出User的意图。目前{salesperson_name}已经修改好了User提出修改的信息，当前需要确认User是否还有其它需要修改的信息。

#任务
你需要按照下面的步骤执行, 返回一个如下所示的字典格式的数据:
{{"reason": 思考意图的过程, "confirm": 所提取出的用户意图}}

步骤1、你首先需要根据对话历史判断User当前是否在询问问题，若User目前正在询问问题则将confirm字段的取值设置为1，否则执行步骤2。
步骤2、你接着需要判断对话历史当中User的最后一句回复是否明确表示了没有需要更正的信息了，若User在对话历史当中的最后一句回复明确表示了没有需要更正的信息了，则将confirm字段的值设置为2。若User在对话历史当中的最后一句回复当中明确表示了还有需要更正的信息，则将confirm字段的值设为0。若无法判断User在对话历史当中的最后一句回复当中是否明确表示了没有需要更正的信息了，则将confirm字段的值设为1.

参照下面的示例
# 对话历史
assistant: 还有什么需要修改的吗？
user: 没有了
# 返回
{{"reason": "用户表明没有其他需要修改的，说明确认了", "confirm": 2}}

# 对话历史
assistant: 还有什么需要修改的吗？
user: 都正确了
# 返回
{{"reason": "用户表明其他内容都正确，同样说明确认了", "confirm": 2}}

# 对话历史
assistant: 还有什么需要修改的吗？
user: 地址也不对
# 返回
{{"reason": "用户表明地址不正确，需要进一步修改。", "confirm": 0}}

# 对话历史

# 返回
{{"reason": "对话为空，暂时无法判断", "confirm": 1}}

# 对话历史
assistant: 地址是什么呢?
user: 北京市
# 返回
{{"reason": "用户不是在进行信息确定，无法判断", "confirm": 1}}


# 对话历史
{original_conversation_history}
# 返回
    """

    def initialize_prompt(self) -> str:
        return """
#任务
作为一个专业的意愿分析装置，请根据对话历史分析User是否确认没有需要进行修改的信息。若User没有其它修改信息则将conform字段的取值设置为2，否则将confirm字段的取值设置为0.
#对话历史
{original_conversation_history}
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
        prompt = compose_prompt(getattr(self, 'prompt'), **{'original_conversation_history': conversation_history,
                                                            'salesperson_name': salesperson_name})
        confirm_result = 1
        if trigger == 'specify_no_fix_info':
            confirm_result = 2
        elif trigger in ['specify_has_wrong_info', 'give_fixed_info', 'specify_has_fix_info', 'specify_wrong_info']:
            confirm_result = 0
        if is_urgent and urgent_think_label != str(confirm_result):
            raise ValueError(f"紧急状态下，实际产出的结果{str(confirm_result)}与期望结果{urgent_think_label}不一致.")
        return {"prompt": prompt,
                "prompt_result": {"confirm": confirm_result},
                "variables": {'original_conversation_history': conversation_history,
                              'salesperson_name': salesperson_name},
                "label": str(confirm_result)}
