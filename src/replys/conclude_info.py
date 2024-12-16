import random
from src.base.reply import ReplyModule
from src.utils import load_json_file, compose_reply
from src.utils import get_information, get_customer_info
from src.utils import compose_prompt, get_conclude_info_num
from src.utils import gen_ask_infos, get_conversation_history
from src.utils import get_conclude_info, question_reply_prompt


class ConcludeInfo(ReplyModule):
    """
    总结信息的对话回复模块，当前模块被触发时，将会替客服机器人生成回复内容及对应的大模型提示词及期望的输出结果
    #角色
你是京东物流的销售运营{salesperson_name}，你目前已经收集完了User的信息，现在你需要向User展示并确认你目前已经收集到的物流信息息是否正确，并配合User进行信息的修改。

#物流信息的重要性
物流信息对于制定价格是十分重要的，物流信息有助于给客户提供个性化的物流服务。

#总结内容
{conclude_info}

# 销售手册(知识库回答)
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
你必须严格按照输出结果的格式来输出结果，并按照下面步骤执行来补全reply字段和reason字段。补全reply字段内容的理由填写到reason字段。
0. 你首先判断{knowledge}中的内容是否与对话中用户的诉求相关：
    0.1 若相关且相关的程度比较高, 你必须要基于用户历史对话记录对找出的内容进行信息提取、总结、润色，形成一个可靠的基础回复信息，该基础回复信息即能解答对话中用户的诉求的疑问又能保障语义回复可靠性作为reply的一部分，然后继续执行后续步骤补全reply；。
    0.2 若不想关或者内容与对话中用户的诉求相关程度不高，则不参考{knowledge}中的信息，直接按照后续流程的1、2、3、4、5步骤进行回复。
步骤1：你首先需要判断对话中用户的诉求是否明确在询问问题，若对话中用户的诉求明确在询问问题，则你需要生成一段{question_reply_prompt}并提醒客户确认信息是否正确的内容补全到reply字段，并将理由补全到reason字段，并停止执行后面的步骤。若对话中用户的诉求没有在询问问题，则执行步骤2。
步骤2：你接着需要判断对话历史当中是否已经出现了总结内容内的全部内容，如果对话历史当中没有总结内容当中的全部内容，则需要你严格按照总结内容的格式向User展示总结内容当中的{n_conclude_info}项信息和询问User信息是否正确的全部内容，并将该内容补全到reply字段，并将推理理由补全reason字段。如果已经在对话历史当中展示了总结内容当中的全部内容，则执行步骤3。
步骤3：你接着需要判断User是否在对话历史当中的最后一句回复表示某项信息出现错误或有问题，如果User在对话历史当中的最后一句回复当中表示某项信息出现错误或有问题，则将配合User完成信息的修正的内容补全到reply字段，并将推理理由补全reason字段。否则执行步骤4。
步骤4：你接着需要将提示User再具体一点指出需要修改的信息或者回复确认信息没有问题的内容补全到reply字段，并将推理理由补全到reason字段。

#注意
在对话中的[强]、[玫瑰]往往代表一些emoji表情
[语音通话记录：未接听] 代表用户发起了通话请求，但是客服没有接听

#对话历史
{conversation_history}
    """

    def initialize_prompt(self) -> str:
        return """
作为京东物流销售{salesperson_name}，当前已经收集好User的信息，需要让User确认是否正确
#总结内容
{conclude_info}
#参考知识
{knowledge_data}

#任务
当前已经收集好User的信息，需要让User确认是否正确

#对话历史
{conversation_history}

#任务
当前已经收集好User的信息，需要让User确认是否正确
#总结内容
{conclude_info}
"""

    def load_templates(self) -> dict:
        return {
            "让客户确认信息话术模版": load_json_file('data/aug_data/replys/conclude_info/templates/让客户确认信息话术模版.json'),
            "提醒客户确认信息话术模版": load_json_file('data/aug_data/replys/conclude_info/templates/提醒客户确认总结的信息.json')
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
        conclude_info = get_conclude_info(get_customer_info(updated_customer_info))
        if trigger in ['initialize', 'company_name', 'address', 'contact_name',
                       'contact_mobile', 'multi_info', 'unwill_answer_address']:
            template = random.choice(getattr(self, 'templates')['让客户确认信息话术模版'])
            reply = compose_reply(template, **{'info_key_values': conclude_info})
            step = "1"
        elif trigger in ['question', 'sale_question', 'chat', 'doubt', 'push_sale_contact', 'specify_no_logistic_service', 'specify_logistic_service']:
            template = random.choice(getattr(self, 'templates')['提醒客户确认信息话术模版'])
            reply = f"{reference_reply}{template}"
            step = "3_"+trigger
        else:
            raise ValueError(f"未针对{trigger}设置处理逻辑")
        if is_urgent and step != urgent_reply_label:
            raise ValueError(f"紧急状态下，实际产出的结果{step}与期望结果{urgent_reply_label}不一致.")
        conversation_history = get_conversation_history(messages, salesperson_name)
        newest_reply = messages[-1]['content'] if len(messages) > 0 else ""
        is_answer_question = True if trigger in ['question', 'sale_question'] and len(knowledge_data) > 0 else False
        prompt = compose_prompt(getattr(self, 'prompt'),
                                **{"salesperson_name": salesperson_name,
                                   "conclude_info": conclude_info,
                                   "newest_reply": newest_reply,
                                   "n_conclude_info": get_conclude_info_num(
                                       updated_customer_info),
                                   'knowledge_data': "\n".join(knowledge_data.get('qiwei_database')),
                                   "conversation_history": conversation_history,
                                   "question_reply_prompt": question_reply_prompt(is_answer_question)})
        return {
            'prompt': prompt,
            'prompt_result': {"reply": reply, "step": step},
            'reply': reply,
            'variables': {"salesperson_name": salesperson_name,
                          "conclude_info": conclude_info,
                          "newest_reply": newest_reply,
                          "n_conclude_info": get_conclude_info_num(
                              updated_customer_info),
                          'knowledge_data': "\n".join(knowledge_data.get('qiwei_database')),
                          "conversation_history": conversation_history,
                          "question_reply_prompt": question_reply_prompt(is_answer_question)},
            'label': step
        }
