import random
from src.utils import load_json_file
from src.utils import compose_prompt
from src.utils import save_data_json
from src.utils import encrypt_conversation
from src.base.llms.request import RequestLLM
from src.base.llms.async_controller import AsyncRequest

json_data = load_json_file('../data/json/log_address_willing_data.json')
async_controller = AsyncRequest()
request_llm = RequestLLM(model_name='gpt-4o')
template = """# 角色
你是一个专业的客户意图识别装置

# 任务
目前客户已经回复了一个他的发货地地址信息，但是发货地地址的精度不够，现在需要根据对话历史，判断客户是否有回复更加精确的发货地地址的意愿。

# 输出
你输出的结果是一个json字典结构的数据，其中必须包含reason字段和answer_willing字段。
在reason字段中你需要分析用户提供详细发货地址的意愿。
如果用户没有提供详细发货地址的意愿，则将answer_willing置为0
如果无法判断用户是否有意愿提供详细发货地址，则将answer_willing置为1
如果用户有意愿提供详细发货地址，则将answer_willing置为2

参考示例：
## 对话历史
assistant: "请您再提供一下发货地址" 
user: "我只是咨询合作模式"
# 返回内容
{{
    "reason": "客户虽然只是咨询合作模式，但是仍有意愿提供详细发货地址",
    "answer_willing": 2
}}

## 对话历史
assistant: "请您再提供一下发货地址" 
user: "1"
# 返回内容
{{
    "reason": "客户回答1，表示愿意回答地址",
    "answer_willing": 2
}}

#对话历史
{original_conversation_history}"""
for i, (key, val) in enumerate(json_data.items()):
    if i > 10:
        break
    conversation_history = " \n ".join([f"user:{v['content']}" if v.get('role',
                                                                        '').lower() == "user" else f"{val['data']['robot_name']}:{v['content']}"
                                        for v in val.get('data', {}).get("messages", [])])
    prompt = compose_prompt(template, **{'original_conversation_history': conversation_history})
    prompt = encrypt_conversation([prompt])[0]
    async_controller.append(request_llm.async_reply(**{'prompt': prompt}))

results = async_controller.run(batch_size=20)
new_json_data = {}
for key, val in enumerate(results):
    val = json_data[str(key)]
    val['result'] = results[int(key)]
    new_json_data[key] = val
save_data_json('../data/result/answer_willing_results.json', new_json_data)
