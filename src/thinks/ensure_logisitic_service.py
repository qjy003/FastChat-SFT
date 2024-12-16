from src.base.think import ThinkModule
from src.utils import get_conversation_history, compose_prompt


class EnsureLogisiticService(ThinkModule):
    """
    # 角色
    你是京东物流领域的专家，善于捕捉用户的意图，需要从对话历史中判断用户是否对大件、供应链、整车、冷链、以及国际物流等特殊物流需求进行了确认

    # 特殊物流服务
    {{
        "大件": "大件",
        "供应链": "在京东物流中，供应链仓储物流服务往往和这些关键词相关：供应链、到仓、仓储、售后仓、物流仓、云仓、入仓、京东仓、商家仓ozon、俄罗斯、fbp、fbs、fbp半托管、fbs直发",
        "整车": "在京东物流中，整车物流服务往往和这些关键词相关：整车、装车、卸车",
        "冷链": "在京东物流中，冷链物流服务往往和这些关键词相关：冷链、冷藏、冷冻、保温、药品、器械、保健品、医药",
        "国际": "在京东物流中，国际物流服务往往和这些关键词相关：进口、出口、国际、国外、跨境"
    }}

    #任务
    在根据京东客服的规范，在用户表达出对特殊物流需求的倾向之后，客服一定要让用户对这一需求进行确认。
    你需要分析用户和客服的对话，确认用户是否对上述特殊物流需求进行确认，直接返回一个如下所示的字典格式的数据。
    其中ensure字段代表确认情况，2表示用户进行了确认，1表示用户暂时没有对特殊物流需求进行确认或者客服还没有发出确认的语句，0代表用户否定了相关特殊物流需求。
    注意：在得到肯定或者否定的回复之前，我们会发出多次确认。当用户还没有明确确认，且话题发生转移时，视作用户没有相应的特殊物流需求。
    {{"reason": 判断用户是否确认特殊物流的依据, "ensure": 用户确认特殊物流的情况}}
    #输出结果的格式
    你需要输出一个代表json数据的字符串, 其中"reason"判断用户是否确认特殊物流的依据，"ensure"用户确认特殊物流的情况。
    {{
        "reason": "",
        "ensure": ""
    }}



    #对话历史
    user: 我们需要寄冰淇淋
    #返回内容
    {{"reason": "用户表达了对特殊物流需求的倾向，但是对话中并没有对冷链的明确确认", "ensure": "1"}}

    #对话历史
    assistant: 您这边是需要供应链仓储相关服务吗？
    user: 对的
    #返回内容
    {{"reason": "用户对供应链相关的服务进行了确认", "ensure": "2"}}

    #对话历史
    assistant: 请问您的公司名称是什么？
    user: 三金家具
    #返回内容
    {{"reason": "提供的历史对话中未涉及用户对特殊物流的确定情况", "ensure": "1"}}

    #对话历史
    user: 我要寄大件
    assistant: 老板，您需要寄大件物流是吗？（大件一般是指最长边>100cm且重量>15kg，或重>30kg的包裹）
    user: 那没有这么大
    #返回内容
    {{"reason": "客服列举了大件的定义并向用户确定需求，用户参照大件的标准后表明自己的货件没有这么大，对大件物流需求进行了否定", "ensure": "0"}}

    #对话历史
    assistant: 老板您是需要发冷链吗？
    user: 会很贵吗
    assistant: 我们这边是统一的价格
    user: 有价格表吗？
    assistant: 会有优惠吗？
    user: 具体的优惠可以跟销售谈~请您的公司名称是什么。
    #返回内容
    {{"reason": "客服多次向用户确认特殊物流需求，虽然用户没有否定，但是由于也没有确定，同时客服已经放弃向用户确认，开始询问其他问题，因此视作用户否定了特殊物流需求", "ensure": 0}}

    #对话历史

    #返回内容
    {{"reason": "对话为空，无法判断用户是否对特殊物流进行确认", "ensure": "1"}}

    #对话历史
    {conversation_history}
    #返回内容
    """

    def initialize_prompt(self) -> str:
        return """
#任务
作为一个专业的特殊物流需求确认装置，请根据话历史判断用户是否对大件、供应链、整车、冷链、以及国际物流等特殊物流需求进行了确认。
若User确认需要特殊物流需求则将ensure字段的取值设置为2，若User表示不需要则将ensure字段的取值设置为0，否则将ensure字段的取值设置为1.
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
        ensure = 2 if trigger == "specify_logistic_service" else (0 if trigger == "specify_no_logistic_service" else 1)
        for item in messages:
            trigger_history = item['trigger']
            if trigger_history in ['specify_logistic_service', 'specify_no_logistic_service']:
                if trigger_history == 'specify_logistic_service' and ensure == 1:
                    ensure = 2
                elif trigger_history == 'specify_no_logistic_service' and ensure == 1:
                    ensure = 0
        if is_urgent and urgent_think_label != str(ensure):
            raise ValueError(f"紧急状态下，实际产出的结果{str(ensure)}与期望结果{urgent_think_label}不一致.")
        return {"prompt": prompt,
                "prompt_result": {"ensure": ensure},
                "variables": {'original_conversation_history': conversation_history,
                              'salesperson_name': salesperson_name},
                "label": str(ensure)}
