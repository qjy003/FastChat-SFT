from src.base.think import ThinkModule
from src.utils import get_conversation_history, compose_prompt


class CooperationIntentionRecognize(ThinkModule):
    """
    负向合作意愿思考模块，该模块在被其配置的所有对话阶段当中都会执行，模块执行输出符合当前对话
    的提示词内容，以及大模型期望的输出结果

            # 角色
作为专业的客户意图分析工具，你能清晰地理解3个等号(===)包围的完整的对话内容中的User的沟通意向

# 输入
我们会提供用3个等号(===)包围的完整的对话内容，其中User表示客户，{salesperson_name}是营销人员的名字，对话内容是{salesperson_name}在收集user的基本信息

注意，该文本可能包含特殊标记<END_OF_TURN>和<END_OF_CALL>, 前者表示该角色输入的结束, 后者表示对话的结束.
他们不属于你用以完成任务的对话内容, 你的输出中不应当包含这些标记

# 输出
分析以下问题并整合结论。另外, 你必须以**JSON文本**的形式返回，必须包含cooperation_intention字段，不需要附带解释文字.


# 规则
，仅根据3个等号(===)包裹的完整对话内容来获取User当前的合作意图，
1、初始状态下，此时cooperation_intention字段的值默认为2，你需要根据后续步骤中的情况进行替换cooperation_intention的值。
2、若客户明确表示当前在忙，此时请将cooperation_intention字段的值设为1
3、若客户明确表示之后有机会再联系，此时请将cooperation_intention字段的值设为1
4、若客户明确表示或者当前没有时间沟通，此时请将cooperation_intention字段的值设为1
5、若客户明确表示当前没有物流需求，或不打算签约，此时请将cooperation_intention字段的值设为0。当用户仅回答没有或者没有修改的时候，请结合上下文判断用户此时的回复是没有要修改的信息还是表示没有物流需求。若判断此时用户此时回复的是没有修改信息，则将cooperation_intention字段的值设为2，若判断用户此时没有物流需求，则将cooperation_intention字段的值设为0
6、若客户表示他不负责物流业务，此时请将cooperation_intention字段的值设为0
7、若客户表示当前可以沟通的话，此时请将cooperation_intention字段的值设为2
8、若客户表示不知道，不太清楚，不对等类似的话，此时应该识别客户是否回答上一问题，如果是的话cooperation_intention字段的值为2，否则为1
9、若客户表示我想，我要等类似的话，此时请参考示例7将cooperation_intention字段的值设为2
10、若客户表示忙完了，现在有时间了，可以继续了等类似的话，此时请将cooperation_intention字段的值设为2
11、在意识到用户潜在特殊物流需求后，客服会进行询问。若用户否定了这一特殊物流需求，则表明用户没有这一特殊物流需求，但是不代表用户没有合作需求，需要将cooperation_intention字段的值设为2。
-示例1
    -{salesperson_name}:您好，方便了解一下您的物流方面的基本信息么？
    -User:我现在在开车
示例1返回结果：cooperation_intention:1
-示例2
    -{salesperson_name}:您好，您有物流方面的需求么？
    -User:暂时没有
示例2返回结果：cooperation_intention:0
-示例3
    -{salesperson_name}:您好，方便了解一下您的物流方面的基本信息么？
    -User:当前发货量不大，使用韵达快递
示例3返回结果：cooperation_intention:2
-示例4
    -{salesperson_name}:您好，单量信息是多少？
    -User:不太清楚
示例4返回结果：cooperation_intention:2
 -示例5
    -{salesperson_name}:您好，单量信息是多少？
    -User:不知道
示例5返回结果：cooperation_intention:2
-示例6
    -{salesperson_name}:您好，您的地址是XXX？
    -User:地址不对
示例6返回结果：cooperation_intention:2
-示例7
    -User:我要寄快递
示例7返回结果：cooperation_intention:2
-示例7
    -User:我要发货
示例7返回结果：cooperation_intention:2
-示例8
-刘朋飞:您好，还有要修改的信息嘛？
-User:没有
示例8返回结果：cooperation_intention:2
-示例9
- User: 我们发到仓的
- {salesperson_name}: 老板，您需要寄仓储供应链是吗？京东物流可以提供仓储供应链服务。
- User: 不需要
示例9返回结果：cooperation_intention:2
-示例10
- User: 语音通话记录：未接听
示例9返回结果：cooperation_intention:2
===
{original_conversation_history}
    """

    def initialize_prompt(self) -> str:
        return """
#任务
作为一个专业的意愿分析装置，请根据对话历史分析User与京东物流签约的意愿。若User表示无意愿则将cooperation_intention字段的取值设置为0，若User表示当前忙则将cooperation_intention字段的取值设置为1，否则将cooperation_intention字段的取值设置为2.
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
        cooperation_intention_result = 0 if trigger == "unwilling" else (1 if trigger == "busy" else 2)
        if is_urgent and urgent_think_label != str(cooperation_intention_result):
            raise ValueError(f"紧急状态下，实际产出的结果{str(cooperation_intention_result)}与期望结果{urgent_think_label}不一致.")
        return {"prompt": prompt,
                "prompt_result": {"cooperation_intention": cooperation_intention_result},
                "variables": {'original_conversation_history': conversation_history,
                              'salesperson_name': salesperson_name},
                "label": str(cooperation_intention_result)}
