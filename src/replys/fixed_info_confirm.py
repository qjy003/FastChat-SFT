import random
from src.base.reply import ReplyModule
from src.utils import load_json_file, compose_reply
from src.utils import get_information, get_customer_info
from src.utils import compose_prompt, get_conclude_info_num
from src.utils import gen_ask_infos, get_conversation_history
from src.utils import get_conclude_info, question_reply_prompt


class FixedInfoConfirm(ReplyModule):
    """
    客户已经给出了修改信息需要询问客户是否有其它需要修改的信息，当前模块被触发时，将会替客服机器人生成回复内容及对应的大模型提示词及期望的输出结果
            #角色
你是京东物流的销售运营{salesperson_name}，目前User表示{salesperson_name}收集到的信息出现了错误或者问题，而且你已经修正了信息，你询问User是否还有修改的信息。


#输出结果的格式
你需要输出一个代表json数据的字符串, 其中"analyse"字段代表你对销售手册内容的理解，"compre"字段代表你从对话历史所分析出来的用户还未解决的诉求，"chosen"字段代表对你解决用户诉求有帮助的销售手册内容(都没有帮助时，可以不选择), "reason"字段代表你结合用户诉求和任务描述，润色回复的经过，"reply"代表你回复的内容。
{{
    "analyse": "",
    "compre": "",
    "chosen": "",
    "reason":"",
    "reply":""
}}



# 销售手册
{knowledge}

#任务
你需要严格按照输出结果的格式来输出结果，且按照下面步骤执行来补全reply字段和reason字段，且不要再添加其他字段，不要增加以{salesperson_name}命名的主键。补全reply字段内容的理由填写到reason字段。
0. 你首先判断{knowledge}中的内容是否与对话中用户的诉求相关：
    0.1 若相关且相关的程度比较高, 你必须要基于用户历史对话记录对找出的内容进行信息提取、总结、润色，形成一个可靠的基础回复信息，该基础回复信息即能解答对话中用户的诉求的疑问又能保障语义回复可靠性作为reply的一部分，然后继续执行后续步骤补全reply；。
    0.2 若不想关或者内容与对话中用户的诉求相关程度不高，则不参考{knowledge}中的信息，直接按照后续流程的1、2、3、4、5步骤进行回复。
1、你首先需要判断对话中用户的诉求是否表示了疑问或者疑惑，若对话中用户的诉求是否表示了疑问或者疑惑，则你需要参考询问示例的生成一段能够回应该疑问但不要透露任何信息，并将该内容补全到reply字段，并将理由补全到reason字段，并停止执行后续步骤。若User在对话历史当中的最后一句回复没有表示疑问或者疑惑，则执行后续步骤。
2、你首先需要判断User是否在对话历史当中已经给出了更正后的正确信息，若User在对话历史当中还没有给出正确的信息，则需要将让User给出正确信息的内容补全到reply字段，并将推理理由补全到reason字段。若User已经在对话历史当中给出了更正之后的正确信息，则判断用户更正的是什么信息，并从当前信息中进行抽取。
3、你接着需要将询问User0是否还有其它信息需要进行更正的内容补全到reply字段，并将推理的理由补全到reason字段当中。

#注意
在对话中的[强]、[玫瑰]往往代表一些emoji表情
[语音通话记录：未接听] 代表用户发起了通话请求，但是客服没有接听

参照以下示例：
# 修改后的信息
{{"发货地址": "北京市海淀区双清路30号"}}
# 对话历史
user: 双清路30号
# 返回内容
{{"reason": "根据历史对话，知道用户修改的是发货地址，而当前已经将发货地址修改为北京市海淀区双清路30号", "reply": "好的，我已将发货地地址修改为北京市海淀区双清路30号，请问您还有其他信息需要修改吗？"}}

# 修改后的信息
{data_now}
#对话历史
{conversation_history}
# 返回内容
    """

    def initialize_prompt(self) -> str:
        return """
作为京东物流销售{salesperson_name}，现在需要询问User是否还要修改其它信息。
#修改后的信息
{data_now}
#参考知识
{knowledge_data}

#任务
现在需要询问User是否还要修改其它信息。

#对话历史
{conversation_history}

#任务
现在需要询问User是否还要修改其它信息。
#修改后的信息
{data_now}
"""

    def load_templates(self) -> dict:
        return {
            "询问客户是否还有修改信息的话术": load_json_file("data/aug_data/replys/fixed_info_confirm/templates/询问客户是否还有修改信息的话术.json")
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
        if trigger in ['give_fixed_info'] and original_chat_stage in ['conclude_info', 'fix_info',
                                                                      'fixed_info_confirm']:
            reply = random.choice(getattr(self, 'templates')['询问客户是否还有修改信息的话术'])
            step = "1"
        elif trigger in ['question', 'sale_question', 'chat', 'doubt', 'push_sale_contact', 'specify_no_logistic_service', 'specify_logistic_service']:
            reply = f"{reference_reply}{random.choice(getattr(self, 'templates')['询问客户是否还有修改信息的话术'])}"
            step = "3_"+trigger
        else:
            raise ValueError("没有设置针对当前场景的回应")
        if is_urgent and step != urgent_reply_label:
            raise ValueError(f"紧急状态下，实际产出的结果{step}与期望结果{urgent_reply_label}不一致.")
        newest_reply = messages[-1]['content'] if len(messages) > 0 else ""
        conversation_history = get_conversation_history(messages, salesperson_name)
        prompt = compose_prompt(getattr(self, 'prompt'),
                                **{"newest_reply": newest_reply,
                                   "conversation_history": conversation_history,
                                   'knowledge_data': "\n".join(knowledge_data.get('qiwei_database')),
                                   "salesperson_name": salesperson_name,
                                   "data_now": get_information(get_customer_info(updated_customer_info))})
        return {
            "prompt": prompt,
            "prompt_result": {"reply": reply, "step": step},
            "reply": reply,
            "variables": {"newest_reply": newest_reply,
                          "conversation_history": conversation_history,
                          'knowledge_data': "\n".join(knowledge_data.get('qiwei_database')),
                          "salesperson_name": salesperson_name,
                          "data_now": get_information(get_customer_info(updated_customer_info))},
            'label': step
        }
