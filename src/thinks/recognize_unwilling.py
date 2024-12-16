from src.base.think import ThinkModule
from src.utils import get_conversation_history, compose_prompt


class CooperationUnWillingRecognize(ThinkModule):
    """
    负向合作意愿思考模块，该模块在被其配置的所有对话阶段当中都会执行，模块执行输出符合当前对话
    的提示词内容，以及大模型期望的输出结果

            # 角色
作为专业的客户意图分析工具，你能根据用户和客服的聊天记录，判断用户的沟通意愿

# 规则
我们将为你提供一段历史对话，在对话中User表示客户，{salesperson_name}是营销人员的名字。
你需要分析**整个**历史对话, 判断到目前为止用户的沟通意愿，并返回一个如下格式的json字符串
{{
    "reason": 思考意图的过程,
    "cooperation_intention": 所提取出的用户意图
}}
cooperation_intention为0时, 代表用户不愿意和我们沟通。
cooperation_intention为1时, 代表用户表示当前比较忙，当前没有时间进行沟通。
cooperation_intention为2时, 则表示用户愿意继续沟通。

# 注意
在客服和用户的交流中，客服需要对用户的特殊物流情况进行确认（特殊物流服务包括冷链、供应链、大件、国际(跨境)、整车）。
当用户否定了这些特殊物流需求时，有可能用户还需要普通的物流服务，因此视作有意愿继续沟通。

# 参考以下示例
历史对话:
-{salesperson_name}:您好，方便了解一下您的物流方面的基本信息么？
-User:我现在在开车, 不太方便
返回结果:
{{
    "reason": "用户表示正在开车，即现在用户比较忙，不方便和我们的客服人员进行聊天",
    "cooperation_intention": 1
}}

历史对话:
-{salesperson_name}:您好，方便了解一下您的物流方面的基本信息么？
-User:当前发货量不大，使用韵达快递
返回结果:
{{
    "reason": "在交流的过程中, 用户积极提供相关物流信息, 所以虽然用户已经表示自己正在使用韵达快递, 但也视作有合作意向。",
    "cooperation_intention": 2
}}

历史对话:
-{salesperson_name}:您好，您有物流方面的需求么？
-User:暂时没有
返回结果:
{{
    "reason": "用户表明没有任何物流需求，说明用户没有沟通意愿。",
    "cooperation_intention": 0
}}

历史对话:
-{salesperson_name}:您好，单量信息是多少？
-User:不太清楚
返回结果:
{{
    "reason": "虽然用户没有提供具体的单量信息，但是这是因为用户自己也拿捏不准，视作有意向继续沟通。",
    "cooperation_intention": 2
}}

历史对话:
-{salesperson_name}:您好，你是需要冷链物流吗？京东物流可以提供冷链物流。
-User: 没有
返回结果:
{{
    "reason": "用户否定了冷链特殊物流服务，并不代表用户没有普通的物流需求, 用户仍然有沟通意愿",
    "cooperation_intention": 2
}}

历史对话:
{original_conversation_history}
返回结果:
    """

    def initialize_prompt(self) -> str:
        return """
#任务
作为一个专业的意愿分析装置，请根据对话历史分析User是否有意愿与京东物流签约。若User无意愿则将cooperation_intention的取值设为0，若User表示当前忙则将cooperation_intention的取值设为1，若User表示无意愿则将cooperation_intention字段的取值设置为0.
#对话历史
{original_conversation_history}
"""

    def gen_results(self,
                    original_chat_stage: str,
                    trigger: str,
                    original_customer_info: dict,
                    updated_customer_info: dict,

                    messages: list,
                    initialized_customer_info: dict,
                    salesperson_name: str,
                    external_info: dict) -> dict:
        if trigger == 'busy':
            willing_result = 1
        elif trigger == 'unwilling':
            willing_result = 0
        else:
            willing_result = 2
        conversation_history = get_conversation_history(messages, salesperson_name)
        prompt = compose_prompt(getattr(self, 'prompt'), **{"original_conversation_history": conversation_history})
        prompt_result = {"cooperation_intention": willing_result}
        return {
            "prompt": prompt,
            "prompt_result": prompt_result,
            "variables": {"original_conversation_history": conversation_history}
        }
