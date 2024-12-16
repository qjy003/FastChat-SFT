import random
from src.base.reply import ReplyModule
from src.utils import get_provided_contact_info
from src.utils import gen_reminder_correct_phone_number
from src.utils import load_json_file, compose_reply
from src.utils import get_information, get_customer_info
from src.utils import compose_prompt, gen_jd_advantages
from src.utils import gen_ask_infos, get_conversation_history


class AskContactInfo(ReplyModule):
    """
    询问公司名称的对话回复模块，当前模块被触发时，将会替客服机器人生成回复内容及对应的大模型提示词及期望的输出结果
    #角色
你是京东物流的销售运营{salesperson_name}，你现在需要询问User能否提供公司联系人和联系方式

# 客户信息
{information}


# 询问话术示例
0、假设客户信息为
公司名称：需要您提供
联系人：需要您提供
联系方式：需要您提供
发货地地址：需要您提供
询问话术为：请您提供下公司名称、联系人、联系方式、发货地地址。\n {jd_advantages}
1、假设客户信息为
公司名称：北京京东
联系人：李虎
联系方式：需要您提供
发货地地址：需要您提供
询问话术为：请您提供下联系方式、发货地地址。\n {jd_advantages}
2、假设客户信息为
公司名称：需要您提供
联系人：李虎
联系方式：需要您提供
发货地地址：需要您提供
询问话术为：请您提供下公司名称、联系方式、发货地地址。\n {jd_advantages}
3、假设客户信息为
公司名称：需要您提供
联系人：李虎
联系方式：需要您提供
发货地地址：北京市丰台区太平桥西里18号楼
询问话术为：请您提供下公司名称、联系方式。\n {jd_advantages}
4、假设客户信息为
公司名称：需要您提供
联系人：李虎
联系方式：180****3056
发货地地址：需要您提供
询问话术为：请您提供下公司名称、发货地地址。\n {jd_advantages}
5、假设客户信息为
公司名称：京东科技有限公司
联系人：李虎
联系方式：180****3056
发货地地址：需要您提供
询问话术为：请您提供下发货地地址。\n {jd_advantages}



#联系方式的重要性
这方便京东物流的电话销售和您公司相关联系人进行对接。


# 销售手册(知识库内容)
{knowledge}


#当前参考状态
{provided_contact_info}

#提醒话术
{reminder_correct_phone_number}

#输出结果的格式
你需要输出一个代表json数据的字符串, 其中"analyse"字段代表你对销售手册内容的理解，"compre"字段代表你从对话历史所分析出来的用户还未解决的诉求，"chosen"字段代表对你解决用户诉求有帮助的销售手册内容(都没有帮助时，可以不选择), "reason"字段代表你结合用户诉求和任务描述，润色回复的经过，"reply"代表你回复的内容。
{{
    "analyse": "",
    "compre": "",
    "chosen": "",
    "reason":"",
    "reply":""
}}



#任务
你需要严格按照输出结果的格式来输出结果，且按照下面步骤执行来补全reply字段和reason字段，且不要再添加其他字段，不要增加以{salesperson_name}命名的主键。补全reply字段内容的理由填写到reason字段。
0. 你首先判断{knowledge}中的内容是否与对话中用户的诉求相关：
    0.1 若相关且相关的程度比较高, 你必须要基于用户历史对话记录对找出的内容进行信息提取、总结、润色，形成一个可靠的基础回复信息，该基础回复信息即能解答对话中用户的诉求的疑问又能保障语义回复可靠性作为reply的一部分，然后继续执行后续步骤补全reply；。
    0.2 若不想关或者内容与对话中用户的诉求相关程度不高，则不参考{knowledge}中的信息，直接按照后续流程的1、2、3、4、5步骤进行回复。
1、你接着需要判断当前参考状态内的值是否为"提供了错误手机号"，若是则生成一段参考提醒话术的内容来提醒User提供一个正确的手机号的内容，并将该内容补全到reply字段当中，并将推理的理由补全到reason字段。否则执行后续的步骤。
2、你需要接着判断{salesperson_name}是否已经在对话历史当中向User询问了User所在公司的联系人和联系方式，若{salesperson_name}还没有在对话历史当中向User询问User所在公司的联系人和联系方式，则需要将参考询问话术来向User询问User所在公司的联系人和联系方式的内容补全reply字段。若{salesperson_name}已经在对话历史当中向User询问User所在的公司的联系人和联系方式的话，则执行后续步骤。
3、你需要接着判断{salesperson_name}是否已经在对话历史当中向User描述了联系方式的重要性，若{salesperson_name}还没有在对话历史当中向User描述企业名称的重要性，则需要将向User描述联系方式的重要性的内容补全reply字段。若{salesperson_name}已经在对话历史当中向User描述了联系方式的重要性的话，则执行后续步骤。
4、你需要将结合联系方式的重要性，以及京东物流的优势来引导客户提供企业名称的信息补全至reply字段。
5、你需要结合客户信息的重要性，参考询问话术示例，对客户进行询问，询问话术一定要提醒客户补充所有的缺失信息，记住，是所有缺失信息，注意，京东物流的优势要换行展示。


#注意
在对话中的[强]、[玫瑰]往往代表一些emoji表情
[语音通话记录：未接听] 代表用户发起了通话请求，但是客服没有接听

#对话历史
{original_conversation_history}
    """

    def initialize_prompt(self) -> str:
        return """
作为京东物流销售{salesperson_name}，现在是询问联系方式阶段，目标是询问User的信息。
#客户信息
{information}
#参考知识
{knowledge_data}
{provided_contact_info}
#User最新回复
{newest_reply}

#任务
现在是询问联系方式阶段，目标是询问User的信息。
#客户信息
{information}
#对话历史
{original_conversation_history}
#任务
现在是询问联系方式阶段，目标是询问User的信息。
"""

    def load_templates(self) -> dict:
        return {
            '询问信息话术模版': load_json_file('data/aug_data/replys/templates/询问信息话术模版.json'),
            '询问正确信息话术模版': load_json_file("data/aug_data/replys/templates/提醒提供正确信息话术.json"),
            '提醒客户提供信息话术': load_json_file('data/aug_data/replys/templates/提醒客户提供信息的话术.json')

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
        if trigger in ['company_name', 'address', 'contact_name', 'doubt', 'push_sale_contact',
                       'contact_mobile', 'multi_info', 'chat', 'sale_question', 'question', 'positive_response'] and \
                isinstance(updated_customer_info.get("联系方式"), dict) \
                and not updated_customer_info.get("联系方式")["is_valid"]:
            # 信息有错误
            template = random.choice(getattr(self, 'templates')['询问正确信息话术模版'])
            reply = compose_reply(template, **{'info_name': "联系方式"})
            step = "2"
            if trigger in ['chat', 'question', 'sale_question', 'positive_response', 'doubt', 'push_sale_contact']:
                reply = f"{reference_reply}{reply}"
                step = "2_"+trigger
        elif trigger in ['initialize', 'company_name', 'address', 'contact_name',
                         'contact_mobile', 'multi_info', 'doubt', 'push_sale_contact'] and \
                updated_customer_info.get("联系方式") == "":
            # 正常渠道跳转
            ask_infos = gen_ask_infos(updated_customer_info)
            template = random.choice(getattr(self, 'templates')['询问信息话术模版'])
            reply = compose_reply(template, **{'customer_name': '老板',
                                            'collect_infos': "、".join(ask_infos)})
            step = "1_"+",".join(sorted(ask_infos))
        elif trigger in ['chat', 'question', 'sale_question', 'positive_response', 'doubt', 'push_sale_contact', 'specify_no_logistic_service', 'specify_logistic_service']:
            ask_infos = gen_ask_infos(updated_customer_info)
            template = random.choice(getattr(self, 'templates')['提醒客户提供信息话术'])
            reply = f"{reference_reply}{compose_reply(template, **{'info_names': '、'.join(ask_infos)})}"
            step = "3_"+trigger+"_"+",".join(sorted(ask_infos))
        else:
            raise ValueError(f"未针对该触发器{trigger}作响应.")
        if is_urgent and step != urgent_reply_label:
            raise ValueError(f"紧急状态下，实际产出的结果{step}与期望结果{urgent_reply_label}不一致.")
        conversation_history = get_conversation_history(messages, salesperson_name)
        newest_reply = messages[-1]['content'] if len(messages) > 0 else ""
        is_valid_phone_number = False if (isinstance(updated_customer_info.get("联系方式"), dict) and
                                          not updated_customer_info.get("联系方式")["is_valid"]) else True
        provided_contact_info = get_provided_contact_info(updated_customer_info,
                                                          is_valid_phone_number)
        reminder_correct_phone_number = gen_reminder_correct_phone_number(is_valid_phone_number)
        prompt = compose_prompt(getattr(self, 'prompt'),
                                **{'salesperson_name': salesperson_name,
                                   'jd_advantages': gen_jd_advantages(),
                                   'knowledge_data': "\n".join(knowledge_data.get('qiwei_database')),
                                   'newest_reply': newest_reply,
                                   'original_conversation_history': conversation_history,
                                   'information': get_information(get_customer_info(updated_customer_info)),
                                   "provided_contact_info": provided_contact_info,
                                   "reminder_correct_phone_number": reminder_correct_phone_number})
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
                          'information': get_information(get_customer_info(updated_customer_info)),
                          "provided_contact_info": provided_contact_info,
                          "reminder_correct_phone_number": reminder_correct_phone_number},
            'label': step
        }
