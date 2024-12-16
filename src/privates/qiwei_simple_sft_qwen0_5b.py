import time
import json
import requests
from src.base.llms.private import PrivateModel


class QiweiSimplifiedSFT(PrivateModel):
    """企微简化版指令微调模型

    Args:
        PrivateModel (_type_): 私有化部署模型
    """
    def inference(self, prompt: str) -> str:
        """给定提示词请求私有化部署的大模型并返回推理结果

        Args:
            prompt (str): 提示词内容

        Returns:
            str: 大模型推理结果
        """
        try:
            # 计算提示文本的长度
            current_length = len(prompt)
            # 构造请求的数据，包括输入文本和参数
            data = {
                "model": "llm",
                # "model": "Qwen1_5-4B-Chat-0827",
                # "prompt": prompt,
                "messages": [{"role": "system", "content": prompt}],
                "temperature": 0.1,
                "max_tokens": 200,
                "stream": False
            }
            headers = {
                "Content-Type":"application/json",
                "Authorization": "ed87fb5b651e02c5ddb4b64e7a4ebae0"
            }
            # 记录请求开始的时间
            start_time = time.time()
            # 发送POST请求
            # url = "http://inference-internal.yanxi-cap.jd.com/inference/service-brknabqp53/v1/chat/completions"
            url = "http://inference-internal.yanxi-cap.jd.com/inference/service-o6bq8aip0a/v1/chat/completions"
            response = requests.post(url, data=json.dumps(data))

            # 检查HTTP响应状态码
            if response.status_code == 200:
                result = ""
                # ***********************************************************************
                # 读取响应内容的每个块，并进行处理
                ret = response.json()
                # print(ret)
                result += ret.get("choices", {})[0].get("message", {}).get("content", "")
                # ***********************************************************************
                # 返回累加的结果
                return result
            else:
                # 如果响应状态码不是200，打印错误信息
                # print(f"请求失败，状态码：{response.status_code}, {response.text}")
                return ""
        except requests.exceptions.RequestException as e:
            # 打印请求异常
            # print(f"请求异常：{e}")
            return ""
    