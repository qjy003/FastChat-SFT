import random
from src.base.reply import ReplyModule
from src.utils import load_json_file, compose_reply, find_last_index
from src.utils import get_information, get_customer_info
from src.utils import compose_prompt, get_conclude_info_num
from src.utils import gen_ask_infos, get_conversation_history
from src.utils import get_conclude_info, question_reply_prompt


class EndConversation(ReplyModule):
    """
    结束对话回复模块，当前模块被触发时，将会替客服机器人生成回复内容及对应的大模型提示词及期望的输出结果
    #角色
你是京东物流的销售运营{salesperson_name}，你目前已经完成了与User的沟通，目前你可以礼貌的结束与User的对话。但当User有疑问或者疑惑，或者向你咨询和寻求帮助的时候，也要回复并解答User的疑问或者疑惑，但你不能泄漏任何信息，必须能做到合理应对User的疑问。

#正式结束语
收到！我快马加鞭为您分配本地的销售，请注意接听电话～

#简单结束语
好的，祝您生活愉快。

#输出结果的格式
你需要输出一个代表json数据的字符串, 其中"analyse"字段代表你对销售手册内容的理解，"compre"字段代表你从对话历史所分析出来的用户还未解决的诉求，"chosen"字段代表对你解决用户诉求有帮助的销售手册内容(都没有帮助时，可以不选择), "reason"字段代表你结合用户诉求和任务描述，润色回复的经过，"reply"代表你回复的内容。
{{
    "analyse": "",
    "compre": "",
    "chosen": "",
    "reason":"",
    "reply":""
}}

#销售手册(参考知识)
{knowledge}



#任务
你需要严格按照输出结果的格式来输出结果，并按照下面步骤执行来补全reply字段和reason字段，且reply字段的内容作为补全{salesperson_name}回复的内容，且不要再添加其他字段，不要增加以{salesperson_name}命名的主键。补全reply字段内容的理由填写到reason字段。
0. 你首先判断{knowledge}中的内容是否与对话中用户的诉求相关：
    0.1 若相关且相关的程度比较高, 你必须要基于用户历史对话记录对找出的内容进行信息提取、总结、润色，形成一个可靠的基础回复信息，该基础回复信息即能解答对话中用户的诉求的疑问又能保障语义回复可靠性作为reply的一部分，然后继续执行后续步骤补全reply；。
    0.2 若不想关或者内容与对话中用户的诉求相关程度不高，则不参考{knowledge}中的信息，直接按照后续流程的1、2、3、4、5步骤进行回复。
步骤1：你首先需要判断对话中用户的诉求是否表示了疑问或者疑惑，若对话中用户的诉求是否表示了疑问或者疑惑，则你需要生成一段{question_reply_prompt}的内容，并将该内容补全到reply字段，并将理由补全到reason字段，并停止执行后续步骤。若User在对话历史当中的最后一句回复没有表示疑问或者疑惑，则执行后续步骤。
步骤2：你接着需要根据对话历史当中User的最后一句回复来判断User目前是否在向你咨询并寻求帮助，若User在对话历史当中的最后一句回复明确表达了向你咨询并寻求帮助的意向，则需要将协助并回复User的内容补全reply字段，并将理由补全到reason字段，并停止执行后续步骤。若User在对话历史当中的最后一句回复没有在向你咨询或寻求帮助，则执行后续步骤。
步骤3：你接着需要根据对话历史的内容判断正式结束语的内容是否在对话历史当中已经出现，若正式结束语的内容没有在对话历史当中出现，则你需要生成一段参考了正式结束语的回复，并将该回复补全到reply字段，并将理由补全到reason字段。
步骤4：注意，对于正结束语"收到！我快马加鞭为您分配本地的销售，请注意接听电话～"和简单结束语"好的，祝您生活愉快。"不要在历史的对话中回复多次，一定注意，一次就行！你只需要正常解答客户问题即可。

#注意
在对话中的[强]、[玫瑰]往往代表一些emoji表情
[语音通话记录：未接听] 代表用户发起了通话请求，但是客服没有接听

#对话历史
{conversation_history}
{salesperson_name}:
    """

    def initialize_prompt(self) -> str:
        return """
作为京东物流销售{salesperson_name}，当前是结束对话阶段

#参考知识
{knowledge_data}

#任务
结束与User的对话

#对话历史
{conversation_history}

#任务
结束与User的对话
"""

    def load_templates(self) -> dict:
        return {
            "正式结束语话术": load_json_file("data/aug_data/replys/end_conversation/templates/正式结束语话术.json"),
            "简短版结束语话术": load_json_file("data/aug_data/replys/end_conversation/templates/简短版结束语话术.json")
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
        # 判断当前客户是否回复可以
        triggers = [m.get('trigger') for m in messages]
        is_agree = (True if find_last_index(triggers,'positive_response') > max([(triggers.index(t) if t in triggers else -1) for t in ['specify_no_fix_info', 'specify_correct_info']]) else False) or trigger == 'positive_response'
        if trigger in ['specify_no_fix_info', 'specify_correct_info']:
            reply = random.choice(getattr(self, 'templates')['正式结束语话术'])
            step = "1"
        elif is_agree and trigger in ['question', 'sale_question', 'chat', 'doubt', 'push_sale_contact', 'positive_response', 'specify_no_logistic_service', 'specify_logistic_service']:
            reply = f"{reference_reply}{random.choice(getattr(self, 'templates')['简短版结束语话术'])}"
            step = "2_"+trigger
        elif trigger in ['question', 'sale_question', 'chat', 'doubt', 'push_sale_contact', 'specify_no_logistic_service', 'specify_logistic_service']:
            reply = f"{reference_reply}"
            step = "3_"+trigger
        else:
            raise ValueError("未针对当前场景设置应对方式")
        if is_urgent and step != urgent_reply_label:
            raise ValueError(f"紧急状态下，实际产出的结果{step}与期望结果{urgent_reply_label}不一致.")
        conversation_history = get_conversation_history(messages, salesperson_name)
        newest_reply = messages[-1]['content'] if len(messages) > 0 else ""
        is_answer_question = True if trigger in ['question', 'sale_question'] and len(knowledge_data) > 0 else False
        prompt = compose_prompt(getattr(self, 'prompt'), **{"conversation_history": conversation_history,
                                                            "salesperson_name": salesperson_name,
                                                            'knowledge_data': "\n".join(
                                                                knowledge_data.get('qiwei_database')),
                                                            "question_reply_prompt": question_reply_prompt(
                                                                is_answer_question),
                                                            "newest_reply": newest_reply})
        return {
            'prompt': prompt,
            'prompt_result': {"reply": reply, "step": step},
            'reply': reply,
            'variables': {"conversation_history": conversation_history,
                          "salesperson_name": salesperson_name,
                          "question_reply_prompt": question_reply_prompt(
                              is_answer_question),
                          "newest_reply": newest_reply,
                          'knowledge_data': "\n".join(knowledge_data.get('qiwei_database')),
                          },
            'label': step
        }
