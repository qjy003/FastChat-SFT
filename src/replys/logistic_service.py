import random
from src.base.reply import ReplyModule
from src.utils import get_provided_contact_info
from src.utils import load_json_file, compose_reply
from src.utils import get_information, get_customer_info
from src.utils import compose_prompt, gen_jd_advantages
from src.utils import gen_ask_infos, get_conversation_history


class EnsureLogisticServiceConversation(ReplyModule):
    """
    询问特殊物流服务类型的对话回复模块
    """

    def initialize_prompt(self) -> str:
        """
        定义询问特殊物流服务类型的对话回复模块的提示词
        Returns:
                询问特殊物流服务类型的对话回复模块的提示词
        """
        return \
            """
        # 角色
        你是京东物流的销售运营{salesperson_name}，对用户所产生顾虑或者疑问进行解答是你的第一职业原则。你需要根据分析销售手册中的内容，看是否需要结合销售手册中的内容进行回复。
        同时，在这个阶段你最关键的任务是根据用户的潜在特殊物流需求, 参考话术进行确认。无论用户是否产生疑惑，你都必须将话术中特殊物流服务的标准进行列举，以便用户更好地确认
        由于这是与客户进行交流，你还需要仔细理解历史对话，你的回复可以顺畅地续写所提供的历史对话，不会让用户发现这条回复来自于不同于之前的客服。
        # 销售手册
        {knowledge_data}
        # 历史对话
        {original_conversation_history}
        # 潜在特殊物流需求
        {information}
        """

    def load_templates(self) -> dict:
        return {
            '确认物流需求话术模版': load_json_file('data/aug_data/replys/logistic_server/templates/确认物流需求话术模版.json'),
            '询问正确信息话术模版': load_json_file("data/aug_data/replys/templates/提醒提供正确信息话术.json"),
        }

    def gen_results(self,
                    original_chat_stage: str,
                    trigger: str,
                    original_customer_info: dict,
                    updated_customer_info: dict,
                    added_customer_info: dict,
                    messages: list,
                    initialized_customer_info: dict,
                    current_chat_stage: str,
                    knowledge_data: dict,
                    reference_reply: str,
                    salesperson_name: str,
                    is_urgent: bool,
                    urgent_reply_label: str,
                    external_info: dict) -> dict:
        if trigger in ['question', 'sale_question']:
            knowledge_data = {'qiwei_database': reference_reply.get('knowledge', [])}
            reference_reply = reference_reply.get('answer', {})
            reference_reply = reference_reply if isinstance(reference_reply, str) else reference_reply.get('result', '')
        else:
            knowledge_data = {'qiwei_database':['空']}

        if trigger == "info" and isinstance(updated_customer_info.get("特殊物流需求"), dict) \
                and not updated_customer_info.get("特殊物流需求")["is_valid"]:
            template = random.choice(getattr(self, 'templates')['询问正确话术模版'])
            reply = compose_reply(template, **{'info_name': "特殊物流需求"})
            step = "2"
        elif trigger in ["chat", "question", "sale_question", "positive_response", 'doubt', 'push_sale_contact', 'logistic_service']:
            ask_infos = [updated_customer_info.get("特殊物流需求", {}).get("value", "")]
            template = random.choice(getattr(self, 'templates')['确认物流需求话术模版'])
            reply = f"{reference_reply}{compose_reply(template, **{'info_names': '、'.join(ask_infos)})}"
            step = "3_"+trigger+"_"+",".join(sorted(['特殊物流需求']))
        else:
            raise ValueError(f"未针对该触发器{trigger}作响应.")

        if is_urgent and step != urgent_reply_label:
            raise ValueError(f"紧急状态下，实际产出的结果{step}与期望结果{urgent_reply_label}不一致.")
        conversation_history = get_conversation_history(messages, salesperson_name)
        newest_reply = messages[-1]['content'] if len(messages) > 0 else ""
        prompt = compose_prompt(getattr(self, 'prompt'),
                                **{'salesperson_name': salesperson_name,
                                   'jd_advantages': gen_jd_advantages(),
                                   'knowledge_data': "\n".join(knowledge_data.get('qiwei_database')),
                                   'newest_reply': newest_reply,
                                   'original_conversation_history': conversation_history,
                                   'information': get_customer_info(updated_customer_info).get("特殊物流需求", "").get("value", "")})
        prompt_result = {"reply": reply, "step": step}
        return {
            'prompt': prompt,
            'prompt_result': prompt_result,
            'reply': reply,
            'variables': {'salesperson_name': salesperson_name,
                          'jd_advantages': gen_jd_advantages(),
                          'newest_reply': newest_reply,
                          'knowledge_data': "\n".join(knowledge_data.get('qiwei_database')),
                          'original_conversation_history': conversation_history,
                          'information': get_information(get_customer_info(updated_customer_info))},
            'label': step
        }
