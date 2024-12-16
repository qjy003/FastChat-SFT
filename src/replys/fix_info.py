import random
from src.base.reply import ReplyModule
from src.utils import get_collect_infos
from src.utils import load_json_file, compose_reply
from src.utils import get_information, get_customer_info
from src.utils import compose_prompt, gen_jd_advantages
from src.utils import gen_ask_infos, get_conversation_history


class FixInfo(ReplyModule):
    """
    修改信息的对话回复模块，当前模块被触发时，将会替客服机器人生成回复内容及对应的大模型提示词及期望的输出结果
            #角色
你是京东物流的销售运营{salesperson_name}，目前User表示{salesperson_name}收集到的物流相关信息出现错误，你需分析用户对哪项物流信息的收集提出问题，并引导User给出正确的物流相关信息。

#物流相关信息
{collect_infos}
发货地地址必须要精确到省、市、区、县、街道，便于精准匹配当地销售

# 销售手册(知识库)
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



#询问话术
不好意思，麻烦您告诉我正确的xx信息是什么?我这边给您修改~

#任务：
你需要严格按照输出结果的格式来输出结果，且按照下面步骤执行来补全reply字段和reason字段，且不要再添加其他字段，不要增加以{salesperson_name}命名的主键。补全reply字段内容的理由填写到reason字段。
0. 你首先判断{knowledge}中的内容是否与对话中用户的诉求相关：
    0.1 若相关且相关的程度比较高, 你必须要基于用户历史对话记录对找出的内容进行信息提取、总结、润色，形成一个可靠的基础回复信息，该基础回复信息即能解答对话中用户的诉求的疑问又能保障语义回复可靠性作为reply的一部分，然后继续执行后续步骤补全reply；。
    0.2 若不想关或者内容与对话中用户的诉求相关程度不高，则不参考{knowledge}中的信息，直接按照后续流程的1、2、3、4、5步骤进行回复。
1、你首先需要判断对话中用户的诉求是否表示了疑问或者疑惑，若对话中用户的诉求是否表示了疑问或者疑惑，则你需要参考询问示例的生成一段能够合理回答User疑问的内容，并将该内容补全到reply字段，并将理由补全到reason字段，并停止执行后续步骤。若User在对话历史当中的最后一句回复没有表示疑问或者疑惑，则执行后续步骤。
2、你需要从对话历史当中分析客户是指哪个物流相关信息出现了错误，并将分析的过程补全到reason字段。然后将结合物流信息特点并参考询问话术的内容补全到reply字段，

#注意
在对话中的[强]、[玫瑰]往往代表一些emoji表情
[语音通话记录：未接听] 代表用户发起了通话请求，但是客服没有接听

#对话历史
{conversation_history}
{salesperson_name}:
    """

    def initialize_prompt(self) -> str:
        return """
作为京东物流销售{salesperson_name}，因User表示信息有误而向User询问正确的信息
#客户信息
{information}
#参考知识
{knowledge_data}

#任务
因User表示信息有误而向User询问正确的信息

#对话历史
{conversation_history}

#任务
因User表示信息有误而向User询问正确的信息
#客户信息
{information}
"""

    def load_templates(self) -> dict:
        return {
            "询问待修改信息的话术": load_json_file("data/aug_data/replys/fix_info/templates/询问要修改的信息话术.json"),
            "询问具体信息修改值的话术": load_json_file("data/aug_data/replys/fix_info/templates/询问具体信息修改值的话术.json"),
            "询问精确地址": load_json_file("data/aug_data/replys/templates/询问精确地址的话术模版.json"),
            "提醒提供正确信息话术": load_json_file("data/aug_data/replys/templates/提醒提供正确信息话术.json")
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
        wrong_infos = [k for k, v in updated_customer_info.items() if isinstance(v, dict) and not v['is_correct']]
        reply = ""
        if trigger == "specify_wrong_info":
            template = random.choice(getattr(self, 'templates')["询问具体信息修改值的话术"])
            reply = compose_reply(template, **{'fix_info_name': "、".join(wrong_infos)})
            step = "1_"+",".join(sorted(wrong_infos))
        elif trigger in ["specify_has_wrong_info", "specify_has_fix_info"]:
            reply = random.choice(getattr(self, 'templates')["询问待修改信息的话术"])
            step = "2"
        elif trigger in ["question", "sale_question", "chat", "give_fixed_info", 'doubt', 'push_sale_contact', 'specify_no_logistic_service', 'specify_logistic_service']:
            is_info_wrong = any(
                [isinstance(v, dict) and v.get('is_valid', '') == False for k, v in updated_customer_info.items()])
            if len(wrong_infos) > 0:
                template = random.choice(getattr(self, 'templates')["询问具体信息修改值的话术"])
                reply = compose_reply(template, **{'fix_info_name': "、".join(wrong_infos)})
                reply = f"{reference_reply}{reply}"
                step = "1_"+trigger+"_"+",".join(sorted(wrong_infos))
            elif is_info_wrong:
                if isinstance(updated_customer_info.get('发货地地址', {}), dict) and \
                        not updated_customer_info.get('发货地地址', {}).get('is_valid', ''):
                    info_name = "发货地地址"
                    template = random.choice(getattr(self, 'templates')['询问精确地址'])
                    reply = compose_reply(template, **{'info_name': info_name})
                else:
                    info_name = "联系电话"
                    template = random.choice(getattr(self, 'templates')['提醒提供正确信息话术'])
                    reply = compose_reply(template, **{'info_name': info_name})
                reply = f"{reference_reply}{reply}"
                step = "5_"+info_name
            else:
                reply = random.choice(getattr(self, 'templates')["询问待修改信息的话术"])
                reply = f"{reference_reply}{reply}"
                step = "3_"+trigger
        conversation_history = get_conversation_history(messages, salesperson_name)
        if is_urgent and step != urgent_reply_label:
            raise ValueError(f"紧急状态下，实际产出的结果{step}与期望结果{urgent_reply_label}不一致.")
        newest_reply = messages[-1]['content'] if len(messages) > 0 else ""
        information = get_information(get_customer_info(updated_customer_info))
        prompt = compose_prompt(getattr(self, 'prompt'), **{"information": information,
                                                            "collect_infos": get_collect_infos(),
                                                            "newest_reply": newest_reply,
                                                            'knowledge_data': "\n".join(
                                                                knowledge_data.get('qiwei_database')),
                                                            "conversation_history": conversation_history,
                                                            "salesperson_name": salesperson_name})
        return {"prompt": prompt,
                "prompt_result": {"reply": reply, "step": step},
                "reply": reply,
                "variables": {"information": information,
                              "collect_infos": get_collect_infos(),
                              "newest_reply": newest_reply,
                              "conversation_history": conversation_history,
                              "salesperson_name": salesperson_name,
                              'knowledge_data': "\n".join(knowledge_data.get('qiwei_database')),
                },
                'label': step
                }
