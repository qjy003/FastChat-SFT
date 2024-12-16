# -*- coding: utf-8 -*-
import time
import os
import sys
current_dir = os.getcwd()
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)
from src.base.llms.request import RequestLLM
from src.utils import compose_prompt
from src.base.llms.async_controller import AsyncRequest
from src.privates.qiwei_simple_sft_qwen0_5b import QiweiSimplifiedSFT

request_model = RequestLLM(model=QiweiSimplifiedSFT)

prompt = """"\n#角色\n你是京东物流的资深营销专家,你的任务是抽取对话历史中客户信息，你能够清晰地理解文本中隐晦的客户信息，\n包括公司名称,联系人,联系方式,托寄物,月发货单量,月物流费用,产品价值,\n产品重量,发货地地址,目前使用快递,特殊物流服务类型这11项信息。\n#对话历史\n===\n李炎:您好！我是京东物流企微运营李炎，之前有电话沟通了解到您有发货需求，我们可以进一步沟通了解下您的情况，给您更加优惠的价格！\n\n请问您所在公司的名称是？\nUser:好,猇亭区头发干百货店(个体工商户)\n李炎:能否请您告知贵公司的联系人及联系方式？\nUser:好啊,丁丽,+86-185-8596-4664\n李炎:可以提供一下具体发货地址么？我为您匹配当地离您最近的销售给您报价沟通，您参考一下\nUser:好啊,上海市金山区枫泾镇枫泾古镇\n李炎:了解到您有发货的需求，您大概1个月能发多少单呀？\nUser:20单\n===\n"""
async_runner = AsyncRequest()
for _ in range(5):
    async_runner.append(request_model.reply(**{'prompt':prompt}))
start_time = time.time()
results = async_runner.run()
end_time = time.time()
print(f"cost time:{end_time-start_time}秒")