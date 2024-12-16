import copy
from src.base.think import ThinkModule
from src.utils import get_info_check_laws
from src.utils import get_collect_info, get_system_info, get_conversation_history, compose_prompt


class AnswerAddressWilling(ThinkModule):
    """
    提取客户回复地址的思考模块，该模块在被其配置的所有对话阶段当中都会执行，模块执行输出符合当前对话
    的提示词内容，以及大模型期望的输出结果

            # 角色
你是一个专业的客户意图识别装置

# 任务
目前客户已经回复了一个他的发货地地址信息，但是发货地地址的精度不够，现在需要根据对话历史，判断客户是否有回复更加精确的发货地地址的意愿。

# 输出
你输出的结果是一个json字典结构的数据，其中必须包含reason字段和answer_willing字段。
在reason字段中你需要分析用户提供详细发货地址的意愿。
如果用户没有提供详细发货地址的意愿，则将answer_willing置为0
如果无法判断用户是否有意愿提供详细发货地址，则将answer_willing置为1
如果用户有意愿提供详细发货地址，则将answer_willing置为2

参考示例：
## 对话历史
assistant: "请您再提供一下发货地址"
user: "我只是咨询合作模式"
# 返回内容
{{
    "reason": "客户虽然只是咨询合作模式，但是仍有意愿提供详细发货地址",
    "answer_willing": "2"
}}

#对话历史
{original_conversation_history}
    """

    def initialize_prompt(self) -> str:
        return """
#输出结果格式
{{
    "asnwer_willing":""
}}
#任务
作为一个专业的意愿分析装置，请根据对话历史分析User回复地址信息的意愿。若User有意愿则将answer_willing字段的取值设置为2，否则将answer_willing字段的取值设置为0.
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
        prompt = compose_prompt(getattr(self, 'prompt'), **{"original_conversation_history": conversation_history})
        answer_willing = 1
        if trigger == "unwill_answer_address":
            answer_willing = 0
        elif updated_customer_info.get("发货地地址", "") != "" and original_customer_info.get("发货地地址", "") == "":
            answer_willing = 2
        elif trigger == "positive_response":
            answer_willing = 2
        if is_urgent and urgent_think_label != str(answer_willing):
            raise ValueError(f"紧急状态下，实际产出的结果{str(answer_willing)}与期望结果{urgent_think_label}不一致.")
        return {'prompt': prompt,
                'prompt_result': {"answer_willing": answer_willing},
                'variables': {"original_conversation_history": conversation_history},
                'label': str(answer_willing)}
