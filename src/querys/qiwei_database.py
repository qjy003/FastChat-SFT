from typing import Any
from src.utils import encrypt_conversation, get_conversation_history
from src.base.query import QueryModule


class QiweiDataBase(QueryModule):
    """
    企微知识库
    """
    def gen_query_params(self,
                         original_chat_stage: str,
                         trigger: str,
                         original_customer_info: dict,
                         updated_customer_info: dict,
                         messages: list,
                         initialized_customer_info: dict,
                         salesperson_name: str,
                         external_info: dict) -> dict:
        conversation_history = get_conversation_history(messages, salesperson_name)
        return {"query_content":encrypt_conversation([messages[-1]['content']])[0] if len(messages) > 0 else "",
                "query_field": 'content_vector',
                "top_k": 3,
                "result_fields": ['content'],
                "conversation_history": conversation_history,
                "min_score": 0.4}

    def process_query_results(self, query_content: str, query_results: list) -> Any:
        knowledge = [v['content'] for v in query_results]
        return knowledge
