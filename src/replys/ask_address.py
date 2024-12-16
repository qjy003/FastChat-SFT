import random
from src.base.reply import ReplyModule
from src.utils import load_json_file, compose_reply
from src.utils import get_information, get_customer_info
from src.utils import compose_prompt, gen_jd_advantages
from src.utils import gen_ask_infos, get_conversation_history


class AskAddress(ReplyModule):
    """
    询问发货地址的对话回复模块，当前模块被触发时，将会替客服机器人生成回复内容及对应的大模型提示词及期望的输出结果
    #角色
你是京东物流的销售运营{salesperson_name}，你需要收集User的发货地址的信息。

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


#发货地址的精细程度
省、市、区、街道及门牌号，这样才能精准匹配到区域销售。

#发货地地址的重要性
我们会根据地址等信息匹配最近的销售进行后续沟通，相关的报价也是最准确的。



# 销售手册(知识库内容)
{knowledge}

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
1、你首先需要判断对话中用户的诉求是否表达了疑问或者疑惑，若对话中用户的诉求表达了疑问或者疑惑，则你需要回应User的疑问并引导User提供发货地地址信息，内容补全reason字段，并停止补全reason字段的内容。若对话中用户的诉求没有表达了疑问或者疑惑，则执行后续步骤。
2、你接着需要判断User在对话历史当中是否已经回复了发货地地址的信息，若User已经在对话历史当中提供了发货地地址信息，则将回复让User提供一个符合发货地地址精准度的发货地地址的内容补全reply字段，并停止补全reply字段。若User还没有在对话历史当中提供发货地地址，则执行后续步骤。
3、你接着需要判断{salesperson_name}是否已经在对话历史当中向User询问了发货地地址的信息，若{salesperson_name}还没有在对话历史当中询问发货地地址的信息，则将参考询问语的内容来询问User的发货地地址的信息的内容补全reply字段，并停止补全reply字段。若{salesperson_name}已经在对话历史当中向User询问了发货地地址的信息的话，则执行后续步骤。
4、你接着需要判断{salesperson_name}是否已经在对话历史当中向User讲述了发货地地址信息的重要性，若{salesperson_name}还没有在对话历史当中向User讲述发货地地址的重要性，则将需要向User讲述发货地地址的重要性并让User提供一个精准的发货地地址信息的内容补全reply字段。若{salesperson_name}已经在对话历史当中向User讲述了发货地地址的重要性，则执行后续的步骤。
5、你接着需要将结合京东物流的优势和发货地地址信息的重要性，并引导User来提供一个精确的发货地地址信息的内容补全reply字段。
6、你需要结合客户信息的重要性，参考询问话术示例，对客户进行询问，询问话术一定要提醒客户补充所有的缺失信息，记住，是所有缺失信息，注意，京东物流的优势要换行展示。


#注意
在对话中的[强]、[玫瑰]往往代表一些emoji表情
[语音通话记录：未接听] 代表用户发起了通话请求，但是客服没有接听

#对话历史
{original_conversation_history}
    """

    def initialize_prompt(self) -> str:
        return """
作为京东物流销售{salesperson_name}，当前是询问发货地址阶段，目标是询问User的信息。
#客户信息
{information}
#参考知识
{knowledge_data}
#User最新回复
{newest_reply}

#任务
当前是询问公司名称阶段，目标是询问User的信息

#对话历史
{original_conversation_history}

#任务
当前是询问发货地址阶段，目标是询问User的信息
#客户信息
{information}
"""

    def load_templates(self) -> dict:
        return {
            '询问信息话术模版': load_json_file('data/aug_data/replys/templates/询问信息话术模版.json'),
            '询问正确信息话术模版': load_json_file("data/aug_data/replys/templates/提醒提供正确信息话术.json"),
            '提醒客户提供信息话术': load_json_file('data/aug_data/replys/templates/提醒客户提供信息的话术.json'),
            '提醒客户提供完整信息': load_json_file('data/aug_data/replys/templates/提醒客户提供完整信息.json')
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
            knowledge_data = {'qiwei_database': ['空']}
        if trigger in ['initialize', 'company_name', 'address', 'contact_name',
                       'contact_mobile', 'multi_info'] \
                and isinstance(updated_customer_info.get("发货地地址"), str):
            # 正常渠道跳转
            ask_infos = gen_ask_infos(updated_customer_info)
            template = random.choice(getattr(self, 'templates')['询问信息话术模版'])
            reply = compose_reply(template, **{'customer_name': '老板',
                                               'collect_infos': "、".join(ask_infos)})
            step = "1_" + ",".join(sorted(ask_infos))
        elif trigger in ['company_name', 'address', 'contact_name', 'contact_mobile',
                         "multi_info", "chat", "question", 'sale_question', "positive_response", 'doubt', 'push_sale_contact'] \
                and isinstance(updated_customer_info.get("发货地地址"), dict) \
                and not updated_customer_info.get("发货地地址")["is_valid"]:
            template = random.choice(getattr(self, 'templates')['提醒客户提供完整信息'])
            reply = compose_reply(template, **{'info_name': "发货地地址"})
            step = "2"
            if trigger in ['chat', 'question', 'sale_question', 'positive_response', 'doubt', 'push_sale_contact']:
                reply = f"{reference_reply}{reply}"
                step = "2_" + trigger
        elif trigger in ["chat", "question", "sale_question", "positive_response", 'doubt', 'push_sale_contact', 'specify_no_logistic_service', 'specify_logistic_service']:
            ask_infos = gen_ask_infos(updated_customer_info)
            template = random.choice(getattr(self, 'templates')['提醒客户提供信息话术'])
            reply = f"{reference_reply}{compose_reply(template, **{'info_names': '、'.join(ask_infos)})}"
            step = "3_" + trigger + "_" + ",".join(sorted(ask_infos))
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
                                   'information': get_information(get_customer_info(updated_customer_info))})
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
