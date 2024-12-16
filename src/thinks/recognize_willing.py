from src.base.think import ThinkModule
from src.utils import get_conversation_history, compose_prompt


class RecognizeWilling(ThinkModule):
    """
    正向合作意愿思考模块，该模块在被其配置的所有对话阶段当中都会执行，模块执行输出符合当前对话
    的提示词内容，以及大模型期望的输出结果

    # 角色
作为专业的客户意图分析师，你能清晰地分析京东物流的客服人员在与客户对话内容中，客户所体现出的合作意向。
其中User表示客户，{salesperson_name}是京东物流客服人员的名字。
{salesperson_name}会在对话中收集User的基本信息，找到有与京东物流进行合作意向的客户，并将这些客户下发给销售进行签约。

注意，该文本可能包含特殊标记<END_OF_TURN>和<END_OF_CALL>, 前者表示该角色输入的结束, 后者表示对话的结束.

# 角色执行任务所需参考规则
规则背景：
根据完整对话内容来获取User当前的合作意图，并以**JSON文本**的形式返回，其中"reason"字段代表判断的依据，"cooperation_intention"字段表明判断结果：1代表无法判断用户合作意向，2代表用户有合作意向，0代表用户无合作意向。

1、初始状态下，此时cooperation_intention字段的值默认为1，你需要根据后续步骤中的情况进行替换cooperation_intention的值。
2、只要用户表明希望联系销售，那么无论用户态度多恶劣，都说明用户有意向合作，需要将cooperation_intention字段的值设为2
3、用户如果明确表示想要使用京东物流、签约京东物流。则将cooperation_intention字段的值设为2
4、如果客户主动提供相关信息、回应客服收集信息的提问，则代表用户希望合作，将意图识别为2。
5、如果客户主动询问京东物流相关信息，则类似“有优惠吗”的提问，则代表用户希望合作，将意图识别为2。
4、若客户明确表示当前没有物流需求，或不打算签约，此时请将cooperation_intention字段的值设为0。
5、若客户明确表达了不满，则将cooperation_intention字段的值设为0。
6、其余情况均将cooperation_intention字段的值设为1

# 角色需执行的任务
你需要按照「角色执行任务所需参考规则」判断生成cooperation_intention的值。另外, 你必须

参考以下示例:
对话：
- User: 那让销售联系我吧/我和销售聊吧/让你们销售和我报价吧
返回内容:
{{"reason": "用户表明想要和销售进行进一步沟通，说明用户有意向合作。",
  "cooperation_intention":2}}

对话：
- User: 我想要签约月结
返回内容:
{{"reason": "用户明确表明希望签约，说明用户非常有意向合作。",
  "cooperation_intention":2}}

对话：
- User: 我不会更换物流合作。
返回内容:
{{"reason": "用户表明不会考虑不会更换目前的物流合作对象，说明用户不会考虑与我们合作",
  "cooperation_intention": 0}}

对话：
- {salesperson_name}: 请问你的公司名称是什么？
- User: 北京科技公司
返回内容:
{{"reason": "用户正常回复我们的提问，说明用户有意向继续合作的意向",
  "cooperation_intention": 2}}

对话：
- User: 我不负责物流这一块/我们没有物流需求/别来烦我了
返回内容:
{{"reason": "用户明确表明不希望和我们交流物流需求，用户没有合作意向",
  "cooperation_intention": 0}}

对话：
- User: 我们发到仓的
- assistant: 老板，您需要寄仓储供应链是吗？京东物流可以提供仓储供应链服务。
- User: 不需要
返回内容:
{{"reason": "京东物流的客服在发现用户潜在特殊物流需求之后会进行确认。用户否定了供应链仓储的特殊物流需求，但不代表用户没有合作意愿",
  "cooperation_intention": "1"}}

对话：
- User: 你们有优惠吗?
返回内容:
{{"reason": "用户主动询问优惠情况，这是与我们物流服务相关的提问，说明用户有与我们进一步合作的意向。",
  "cooperation_intention": 2}}

对话：
- User: 你们太贵了，价格太高了，时效太差了
返回内容:
{{"reason": "用户在言语中对我们服务表达不满，说明用户并不考虑与我们合作",
  "cooperation_intention": 0}}

对话：

返回内容：
{{"reason": "对话为空，无法判断意向",
  "cooperation_intention": 1}}

对话:
- User: 我通过了你的联系人验证请求，现在我们可以开始聊天了"
返回内容：
{{"reason": "用户刚通过好友申请，还未正式聊天，无法判断用户合作意愿",
  "cooperation_intention": 1}}

对话：
{original_conversation_history}
返回内容：
    """

    def initialize_prompt(self) -> str:
        return """
#任务
作为一个专业的意愿分析装置，请根据对话历史分析User是否有意愿与京东物流签约。若User有意愿则将cooperation_intention的取值设为2，若User表示无意愿则将cooperation_intention字段的取值设置为0，其余情况则将cooperation_intention字段的取值设置为1.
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
        conversation_history = get_conversation_history(messages, salesperson_name)
        prompt = compose_prompt(getattr(self, 'prompt'), **{'original_conversation_history': conversation_history,
                                                            'salesperson_name': salesperson_name})
        cooperation_intention_result = 0 if trigger == "unwilling" else (2 if trigger in ['multi_info', 'company_name'
                                                                                          'address', 'contact_name',
                                                                                          'contact_mobile'] else 1)
        return {"prompt": prompt,
                "prompt_result": {"cooperation_intention": cooperation_intention_result},
                "variables": {'original_conversation_history': conversation_history,
                              'salesperson_name': salesperson_name}}
