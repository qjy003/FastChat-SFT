from src.base.think import ThinkModule
from src.utils import get_conversation_history, compose_prompt
from src.utils import get_conclude_info


class InfoConfirm(ThinkModule):
    """
    在信息确认环节的客户信息确认意图识别

    #角色
你是一个专业的User回复结果分析与判断的机器人，能够准确地判断出User的意图。目前{salesperson_name}已经收集好了客户的物流信息，并展示给User让User来进行确认。

#总结信息
{conclude_info}

#任务
你需要输出一个字典格式的数据，且字典当中仅包含有confirm字段和reason字段。
1、你首先需要判断{salesperson_name}是否已经在对话历史当中向User展示了总结信息的内容，若{salesperson_name}还没有向User展示总结信息的内容，则将confirm字段的取值设置为1(无法判断)，将推理过程填充至reason字段。若{salesperson_name}已经向User展示了总结信息的内容，则执行后续的步骤。
2、你接着需要判断User在对话历史当中的最后一句回复当中，是否明确地表示了{salesperson_name}展示的总结信息的内容没有问题。若User在对话历史当中的最后一句回复当中，明确地表示了{salesperson_name}展示的总结信息的内容没有问题，则将confirm字段的取值设置为2(确认无误)，将推理过程填充至reason字段。若User在对话历史当中的最后一句回复当中没有明确表示{salesperson_name}展示的总结信息的内容没有问题，则继续执行后续步骤。
3、你接着需要判断User在对话历史当中的最后一句回复当中，是否明确地表示了{salesperson_name}所展示的总结信息的内容存在问题或者错误。若User在对话历史当中的最后一句回复当中，明确表示了{salesperson_name}所展示的总结信息的内容存在问题或者错误，则将confirm字段的取值设置为0(存在问题)，将推理过程填充至reason字段。若User在对话历史当中的最后一句回复当中，没有明确表示{salesperson_name}所展示的总结信息的内容存在问题或者错误，则执行步骤3。
4、你接着需要判断User在对话历史当中的最后一句回复当中，是否User明确地表示要修改某项信息。若User在对话历史当中的最后一句回复当中，User明确表示了要修改某项信息，则将confirm字段的取值设置为0(修改信息)，将推理过程填充至reason字段。若User在对话历史当中的最后一句回复当中，没有明确表示要修改信息，则将confirm字段的取值设置为1(无法判断)，并将推理过程补全至reason字段。

#注意
在对话中的[强]、[玫瑰]往往代表一些emoji表情

#对话历史
{conversation_history}
{salesperson_name}:
    """

    def initialize_prompt(self) -> str:
        return """
#任务
作为一个专业的意愿分析装置，请根据对话历史分析User是否确认信息正确。若User表示信息正确则将conform字段的取值设置为2，否则将confirm字段的取值设置为0.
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
        if trigger == 'specify_correct_info':
            confirm_result = 2
        elif trigger in ['specify_has_wrong_info', 'specify_wrong_info', 'give_fixed_info']:
            confirm_result = 0
        else:
            confirm_result = 1
        conclude_info = get_conclude_info(updated_customer_info)
        conversation_history = get_conversation_history(messages, salesperson_name)
        prompt = compose_prompt(getattr(self, 'prompt'),
                                **{'conclude_info': conclude_info,
                                   'conversation_history': conversation_history,
                                   'salesperson_name': salesperson_name})
        prompt_result = {'confirm': confirm_result}
        if is_urgent and urgent_think_label != str(confirm_result):
            raise ValueError(f"紧急状态下，实际产出的结果{str(confirm_result)}与期望结果{urgent_think_label}不一致.")
        return {
            'prompt': prompt,
            'prompt_result': prompt_result,
            'variables': {'conclude_info': conclude_info,
                          'conversation_history': conversation_history,
                          'salesperson_name': salesperson_name},
            'label': str(confirm_result)
        }
