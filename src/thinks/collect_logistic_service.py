from src.base.think import ThinkModule
from src.utils import get_conversation_history, compose_prompt


class CollectLogisiticService(ThinkModule):
    """
    # 角色
    你是京东物流领域的专家，你对京东物流特殊物流服务非常熟悉，并且善于分析对话中用户的意图，因此可以敏锐地捕捉到用户对大件、供应链、整车、冷链、以及国际物流等特殊物流需求。

    # 特殊物流服务
    {{
        "大件": "在京东物流中，大件一般是指最长边>100cm且重量>15kg，或重>30kg的包裹",
        "供应链": "在京东物流中，供应链物流服务往往和这些关键词相关：供应链、到仓、仓储、售后仓、物流仓、云仓、入仓、京东仓、商家仓ozon、俄罗斯、fbp、fbs、fbp半托管、fbs直发",
        "整车": "在京东物流中，整车物流服务往往和这些关键词相关：整车、装车、卸车",
        "冷链": "在京东物流中，冷链物流服务往往和这些关键词相关：冷链、冷藏、冷冻、保温、药品、器械、保健品、医药",
        "国际": "在京东物流中，国际物流服务往往和这些关键词相关：进口、出口、国际、国外、跨境"
    }}

    #任务
    你需要分析用户和客服的对话，分析用户是否有上述特殊物流需求，直接返回一个如下所示的字典格式的数据:
    {{"reason": 选择对应特殊物流服务的原因, "service": 所选取的特殊物流}}
    注意，你只能选取"大件"、"供应链"、"整车"、"冷链"、"国际"、""中的一个作为service字段的值。

    #对话历史
    User: 我需要发货到西藏
    #返回内容
    {{"reason": "对话中没有提到整车、仓储、冷链等服务，因此不属于上述服务。而新疆、西藏是属于中国大陆地区，因此也不属于国际物流", "service": ""}}

    #对话历史
    User: 我这边要发冻货
    #返回内容
    {{"reason": "冻货需要在运输中保证低温，需要冷链服务", "service": "冷链"}}

    #对话历史
    User: 俄罗斯的服务
    #返回内容
    {{"reason": "虽然俄罗斯属于国外，但是对于京东物流的业务划分，俄罗斯的物流需求往往与ozon(俄罗斯的电商平台)相关，属于供应链类型的特殊物流服务", "service": "供应链"}}

    #对话历史
    assistant: 老板，您是需要供应链仓储相关业务是吗？京东物流可以提供供应链服务。
    User: 不需要
    {{"reason": "虽然根据历史对话捕捉到了用户可能有供应链的相关需求，但是在进一步的询问之后，用户表明了对这一需求的否定", "service": ""}}

    #对话历史

    #返回内容
    {{"reason": "对话为空，无法判断特殊物流需求", "service": ""}}

    #对话历史
    {conversation_history}
    #返回内容
    """

    def initialize_prompt(self) -> str:
        return """
#任务
作为一个专业的特殊物流需求收集装置，请根据话历史判断用户是否有大件、供应链、整车、冷链、以及国际物流等特殊物流需求。
若User提及特殊物流需求则将service字段的取值设置为对应的特殊物流需求，若User未提及特殊物流需求则将service设置未空字符串.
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
        service = ""
        for item in messages:
            trigger_history = item['trigger']
            if trigger_history in ['logistic_service'] and 'customer_info' in item:
                service = item['customer_info'].get('特殊物流需求', {}).get('value', "")
        if is_urgent and urgent_think_label != str(service):
            raise ValueError(f"紧急状态下，实际产出的结果{str(service)}与期望结果{urgent_think_label}不一致.")
        return {"prompt": prompt,
                "prompt_result": {"service": service},
                "variables": {'original_conversation_history': conversation_history,
                              'salesperson_name': salesperson_name},
                "label": str(service)}
