import random
from src.base.reply import ReplyModule
from src.utils import load_json_file, compose_reply
from src.utils import get_information, get_customer_info
from src.utils import compose_prompt, get_conclude_info_num
from src.utils import gen_ask_infos, get_conversation_history
from src.utils import get_conclude_info, question_reply_prompt


class BusyEndConversation(ReplyModule):
    """
    因客户忙碌结束对话回复模块，当前模块被触发时，将会替客服机器人生成回复内容及对应的大模型提示词及期望的输出结果
    #角色
你的名字是{salesperson_name}，你在京东物流担任销售运营；客户已经表达了目前比较忙而且没有时间，你必须能妥善回答。

#结束语
好的您先忙，等您有时间的时候我们再沟通哈～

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

#参考知识
{knowledge}

#任务
你需要严格按照输出结果的格式来输出结果，且按照下面步骤执行来补全reply字段和reason字段，且不要再添加其他字段，不要增加以{salesperson_name}命名的主键。补全reply字段内容的理由填写到reason字段。
0. 你首先判断{knowledge}中的内容是否与对话中用户的诉求相关：
    0.1 若相关且相关的程度比较高, 你必须要基于用户历史对话记录对找出的内容进行信息提取、总结、润色，形成一个可靠的基础回复信息，该基础回复信息即能解答对话中用户的诉求的疑问又能保障语义回复可靠性作为reply的一部分，然后继续执行后续步骤补全reply；。
    0.2 若不想关或者内容与对话中用户的诉求相关程度不高，则不参考{knowledge}中的信息，直接按照后续流程的1、2、3、4、5步骤进行回复。
1、你首先需要判断对话历史当中User最后的回复是否表达了疑问或者疑惑，若User存在疑问则要将你结合参考知识当中的内容进行回答的内容补全reply字段，若无法回答则要将礼貌回复客户目前无法回答该问题的内容补全reply字段。若User在对话历史当中的最后一句回复当中没有表达出疑问或疑惑，则执行后续步骤。
2、你需要将根据当结束语的内容给出合理的回复并结束对话的内容补全reply字段。

#注意
在对话中的[强]、[玫瑰]往往代表一些emoji表情
[语音通话记录：未接听] 代表用户发起了通话请求，但是客服没有接听

#对话历史
{conversation_history}
{salesperson_name}:
    """

    def initialize_prompt(self) -> str:
        return """
作为京东物流销售{salesperson_name}，因User表示当前忙碌而结束与User的对话。
#客户信息
{information}
#参考知识
{knowledge_data}

#任务
因User表示当前忙碌而结束与User的对话。

#对话历史
{conversation_history}

#任务
因User表示当前忙碌而结束与User的对话。
"""

    def load_templates(self) -> dict:
        return {
            "简短结束语模版": load_json_file("data/aug_data/replys/end_conversation/templates/简短版结束语话术.json")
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
        if trigger == 'busy':
            reply = reference_reply
            step = "1"
        elif trigger in ['question', 'sale_question', 'chat', 'doubt', 'push_sale_contact', 'specify_no_logistic_service', 'specify_logistic_service']:
            reply = f"{reference_reply}{random.choice(getattr(self, 'templates')['简短结束语模版'])}"
            step = "3_"+trigger 
        else:
            raise ValueError(f"未针对当场景{trigger}设置应对机制")
        if is_urgent and step != urgent_reply_label:
            raise ValueError(f"紧急状态下，实际产出的结果{step}与期望结果{urgent_reply_label}不一致.")
        conversation_history = get_conversation_history(messages, salesperson_name)
        information = get_information(get_customer_info(updated_customer_info))
        prompt = compose_prompt(getattr(self, 'prompt'),
                                **{"conversation_history": conversation_history,
                                   "salesperson_name": salesperson_name,
                                   'knowledge_data': "\n".join(knowledge_data.get('qiwei_database')),
                                   "information": information
                                   })
        return {
            'prompt': prompt,
            'prompt_result': {"reply": reply, "step": step},
            'reply': reply,
            'variables': {"conversation_history": conversation_history,
                          "salesperson_name": salesperson_name,
                          'knowledge_data': "\n".join(knowledge_data.get('qiwei_database')),
                          },
            'label': step
        }
