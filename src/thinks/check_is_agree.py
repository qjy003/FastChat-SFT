import random
from src.base.think import ThinkModule
from src.utils import compose_prompt, get_conversation_history


class CheckIsAgree(ThinkModule):
    """
    检查客户是否同意后续跟进
    """

    def initialize_prompt(self) -> str:
        """
        定义提示词内容
        Returns:
            提示词
        """
        return """
        #输出结果格式
        {{
            "is_agree":""
        }}
        #任务
        作为一个专业的客户后续跟进配合度分析器，请根据对话历史分析User愿意配合销售后续跟进的意愿。若User有意愿则将is_agree字段的取值设置为2，否则将is_agree字段的取值设置为0.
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
        if trigger in ["push_sale_contact", "sale_question"]:
            answer_willing = 2
            label = trigger
        else:
            answer_willing = 0
            label = str(answer_willing) + '_' + random.choice(['1', '2', '3'])
        if is_urgent and urgent_think_label[0] != label[0]:
            raise ValueError(f"紧急状态下，实际产出的结果{label[0]}与期望结果{urgent_think_label[0]}不一致.")
        return {'prompt': prompt,
                'prompt_result': {"is_agree": answer_willing},
                'variables': {"original_conversation_history": conversation_history},
                'label': str(label)
                }
