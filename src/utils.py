import re
import os
import copy
import json
import string
import random
import colorama
import warnings
import requests

from typing import Any
from datetime import datetime
from src.config import COLLECT_INFO, MAP_KEY_UNIT
from matplotlib import pyplot as plt

plt.rcParams['font.family'] = 'Songti SC'


def save_rows_json(rows: list, file_path: str):
    """
    将存放于列表当中的字典类型的变量保存至一个json文件当中

    Args:
        rows: 待保存的列表变量数据
        file_path: 目标保存的文件路径

    Returns:
        无
    """
    if os.path.exists(file_path):
        with open(file_path, 'a') as file:
            for row in rows:
                file.write(json.dumps(row, ensure_ascii=False) + "\n")
    else:
        with open(file_path, 'w') as file:
            for row in rows:
                file.write(json.dumps(row, ensure_ascii=False) + "\n")


def compose_prompt(prompt, **kwargs) -> str:
    """
    基于输入的变量数据来构造真实的提示词内容

    Args:
        prompt: 待填充的提示词模版
        **kwargs: 提示词模版内各占位符所对应的取值

    Returns:
        填充完占位符对应实际取值之后的提示词
    """
    tmp_prompt = copy.deepcopy(prompt)
    for key, value in kwargs.items():
        tmp_prompt = tmp_prompt.replace("{" + key + "}", str(value))
    return tmp_prompt


def gen_jd_advantages() -> str:
    """
    生成京东物流的优势介绍内容

    Returns:
        京东物流的优势介绍内容
    """
    return "京东物流的时效有保障，而且格便宜。成为京东的月结客户可以享受更多的优惠。"


def match_phone_and_landline_numbers(text) -> list:
    """
    在给定文本中匹配并提取所有手机号码和座机号码。

    参数:
    text: str - 需要搜索号码的文本。

    返回:
    list of str - 包含所有匹配的手机和座机号码的列表。

    注意:
    手机号码匹配模式支持国际格式（如: +86）和国内常见格式，
    座机号码匹配模式支持常见区号-号码格式。
    """
    # 匹配手机号码的正则表达式模式（包括国际格式和国内格式）
    phone_pattern = r'(?:\+?86 ?-?)?1[3-9]\d{9}'
    # 匹配座机号码的正则表达式模式（三位区号-八位号码或四位区号-七位号码）
    landline_pattern = r'\d{3}-\d{8}|\d{4}-\d{7}'

    # 使用正则表达式查找所有匹配的手机和座机号码，并将它们合并为一个列表返回
    numbers = list(re.findall(phone_pattern, text)) + list(re.findall(landline_pattern, text))

    return numbers


def encrypt(string: str) -> str:
    """
    对给定字符串进行简单的加密操作。

    参数:
    string: str - 需要加密的原始字符串。

    返回:
    str - 加密后的字符串。

    加密逻辑:
    如果字符串长度大于等于4，则保留首尾部分，中间部分用"****"替换；
    如果字符串长度小于4，则保留前半部分，后半部分用"x"填充。
    """
    length = len(string)
    # 如果字符串长度大于等于4，则处理中间部分
    if length >= 4:
        mid_start = (length - 4) // 2  # 计算中间部分开始的位置
        mid_end = mid_start + 4  # 计算中间部分结束的位置
        encrypted = string[:mid_start] + "xxxx" + string[mid_end:]  # 替换中间部分为"****"
    else:
        # 如果字符串长度小于4，则处理较短字符串的情况
        mid = length // 2  # 计算字符串的中间位置
        encrypted = string[:mid] + "x" * (length - mid)  # 从中间位置开始，用"x"填充剩余部分

    return encrypted


def get_information(customer_info) -> str:
    """
    获取当前需要继续去获取的信息
    Args:
        customer_info: 客户的信息

    Returns:
        当前需要继续去获取的信息
    """
    processed_info = []
    count = 0
    for index, key in enumerate(list(customer_info.keys())):
        value = customer_info.get(key)
        value = value if isinstance(value, str) else value.get('value', '')
        if key == '发货地地址':
            # 判断地址是否可以被解析
            if value == "":
                processed_info.append(f"{count + 1}.{key}：需要您提供")
                count += 1
            elif not get_detail_address(customer_info.get('发货地地址')):
                # 地址解析失败，添加提示信息
                processed_info.append(f"{count + 1}.{key}：需要您提供更精确的地址")
                count += 1
            else:
                processed_info.append(f"{count + 1}.{key}：需要您提供")
                count += 1
        else:
            # 其他信息要保证全文实时提取
            processed_info.append(f"{count + 1}.{key}：'需要您提供'")
            count += 1
    return " \n ".join(processed_info)


# 获取详细地址信息，包含集配站地址解析
def get_detail_address(address_str):
    try:
        # 发送请求到集配站地址解析服务
        url = "http://g.jsf.jd.local/com.jd.wl.wurui.api.open.customer.business.GeoJsfService/map/getJDRegionInfoClue/47405"
        # datas = json.dumps([address_str, "1"])  # 构造请求数据
        datas = json.dumps({
            "address_str": address_str
        })
        r = requests.post(url, data=datas, headers={"token": "WREFDJ34"})  # 发送POST请求
        return_dict = json.loads(s=r.text)  # 解析返回的JSON数据

        # 提取省份、城市、区域、经纬度等信息
        province = return_dict["data"].get("province", '')
        city = return_dict["data"].get("city", '')
        distinct = return_dict["data"].get("distinct", '')
        longitude = return_dict["data"].get("longitude", -1)
        latitude = return_dict["data"].get("latitude", -1)

        # 解析集配站信息
        site_json_0 = return_dict["data"].get('siteJson', '')
        site_name = ""
        if site_json_0 != '':
            site = json.loads(site_json_0)
            site_name = site.get("stationName", '') if site else ''
            road = site.get("road", '') if site else ''

        # 解析集配站地址信息
        collection_json_0 = return_dict["data"].get('jipeiJson', '')
        if collection_json_0 != '':
            collection = json.loads(collection_json_0)
            collection_name = collection.get("stationName", '') if collection else ''
            collection_road = collection.get("road", '') if collection else ''

        # 判断集配站名称是否存在，若存在返回True，否则返回False
        return True if site_name not in ['', '无结果'] else False
    except Exception as e:
        # 若发生异常，返回False
        warnings.warn(f"{e}")
        return False


def encrypt_conversation(conversation: list) -> list:
    """
    加密对话数据

    Args:
        conversation: 待加密的对话数据
        customer_info: 当前的客户信息
        encrypt_flag: 是否加密相应部分内容

    Returns:
        加密后的对话数据
    """
    encrypted_conversation = []  # 初始化加密后的对话内容列表
    for chat_content in conversation:
        # 匹配对话内容中的电话号码和座机号码
        tmp_mobiles = match_phone_and_landline_numbers(chat_content)
        encrypted_chat_content = chat_content  # 初始化加密后的单条对话内容
        if len(tmp_mobiles) > 0:
            # 将匹配到的电话号码添加到类属性中，用于后续处理
            # self.mobiles.extend(tmp_mobiles)
            # 遍历匹配到的电话号码，替换原始对话内容中的电话号码为加密后的形式
            for tmp_mobile in tmp_mobiles:
                encrypted_chat_content = encrypted_chat_content.replace(tmp_mobile, encrypt(tmp_mobile))
        encrypted_chat_content = encrypted_chat_content.replace('密码', '')
        # 发货地地址, 联系人, 公司名称 加密
        # if encrypt_flag:  # 参数控制开关
        #     for item in ['发货地地址', '联系人', '公司名称']:
        #         if customer_info[item] in encrypted_chat_content and len(customer_info[item]) > 1:
        #             if item == '发货地地址' and self.address == '':
        #                 self.address = self.key_values[item]
        #             elif item == '联系人' and self.contract == '':
        #                 self.contract = self.key_values[item]
        #             elif item == '公司名称' and self.company_name == '':
        #                 self.company_name = self.key_values[item]
        #             else:
        #                 pass
        #             encrypted_chat_content = encrypt_others(self.key_values[item], encrypted_chat_content)
        # 将加密后的单条对话内容添加到列表中
        encrypted_conversation.append(encrypted_chat_content)

    # 去除重复的电话号码，并更新类属性
    # self.mobiles = list(set(self.mobiles))
    return encrypted_conversation  # 返回加密后的对话内容列表


def load_json_file(path: str) -> json:
    """当前待导入的json文件的路径

    Args:
        path (str): json文件所对应的路径

    Returns:
        json: 字典变量
    """
    with open(path, 'r') as f:
        data = json.load(f)
        return data


def compose_reply(template: str, **kwargs):
    """
    生成真实可用的话术返回内容
    Args:
        template:话术模版
        kwargs:话术模版当中占位符与其对应的填充内容
    Returns:
        合成后的真实返回话术内容
    """
    tmp_template = copy.deepcopy(template)
    for key, value in kwargs.items():
        tmp_template = tmp_template.replace("{" + key + "}", str(value))
    return tmp_template


def get_collect_info(customer_info: dict) -> (str, int):
    """
    获取当前还未收集到的信息名称组成的内容

    Args:
        customer_info: 客户信息

    Returns:
        待收集的客户信息
    """
    collect_info = [k for k, v in customer_info.items()]
    return ",".join(collect_info), len(collect_info)


def get_conversation_history(messages: list, salesperson_name: str) -> str:
    """
    获取可以用于填充至提示词prompt当中的对话历史数据

    Args:
        messages: 对话历史
        salesperson_name: 客服人员的名字

    Returns:

    """
    conversation_history = " \n ".join(
        [f"User:{m['content']}" if m['role'] == 'customer' else f"{salesperson_name}:" + m['content'] for m in
         messages])
    return conversation_history


def get_system_info(system_info: dict) -> dict:
    """
    获取用于填充到提示词当中

    Args:
        system_info: 系统信息

    Returns:
         客户信息的加密字符串，如果客户信息为空则返回空字符串。
    """
    if len(system_info) > 0:
        # 初始化客户信息字符串
        customer_info = "User:我的信息是"
        # 收集所有键值对，格式化为"键:值"的列表
        info = [f"{key}:{value}" for key, value in system_info.items() if value != ""]
        # 将信息列表连接到客户信息字符串，以逗号分隔
        customer_info += ":" + ",".join(info)
        # 加密客户信息并返回第一条记录
        return encrypt_conversation([customer_info])[0]
    else:
        # 如果没有客户信息，返回空字符串
        return ""


def get_info_check_laws():
    """
            获取关键物流信息的检查提示词信息

            Returns:
                str: 检查提示词信息字符串
            """
    info_check_laws = []
    for index, collect_info in enumerate(COLLECT_INFO, start=4):
        if collect_info['col_name'] == '月发货单量':
            info_check_laws.append(
                f"""
    {index}.你接着按照月发货单量的如下解释「{collect_info['explanation']}」,分析User在对话历史当中是否提供了User的{collect_info['value']}的信息，
    {index}.1. 若User提供了{collect_info['value']}的信息，则需要按照如下规则来提取并计算[月发货单量]
    {index}.1.1. 如果用户提供的是每日的发货单量，请将其乘以30，转化成单位为单的阿拉伯数字格式的数值，得到[月发货单量]。
    {index}.1.2. 如果用户提供的是每周的发货单量，请将其乘以4，并转化成单位为单的阿拉伯数字格式的数值，得到[月发货单量]。
    {index}.1.3. 如果用户提供的是每年的发货单量，请将其除以12，转化成单位为单的阿拉伯数字格式的数值，得到[月发货单量]。
    {index}.1.4. 如果用户提供的是一个数值范围，请取范围的最大值来计算，并转化成单位为单的阿拉伯数字格式的数值，得到[月发货单量]
    {index}.1.5. 如果用户提供的是大于某个值A（例如六十几单），或者不足某个值A（不到40单），或者某个值A左右（60单左右），请提取A（注意有一个特例，如果是四十几单，则提取为50单，因为四十多单比较靠近50单的一个特殊标准），并转化成单位为单的阿拉伯数字格式的数值，得到[月发货单量]
    {index}.1.6. 如果用户描述了一个大概的数字，则按照如下规则进行映射「几百=500，几千=5000，几十=50，上万=10000，上千=1000」，并转化成单位为单的阿拉伯数字格式的数值，得到[月发货单量]
    {index}.1.7. 如果用户的描述涉及重量（如吨、公斤）或金额（如元、万元），代表用户未提供有效月发货单量，则将空字符串作为[月发货单量] 
    {index}.2. 按照月发货单量的如下解释「{collect_info['explanation']}」,判断若User未提供{collect_info['value']}的信息则将空字符串作为[月发货单量] 
    {index}.3. 最终统一将\"{collect_info['col_name']}\"字段对应的值修改为以上步骤中最终提取的[月发货单量],请严格注意** 请忽略任何不包含数值的信息，[月发货单量]中所有的数值都应转换为阿拉伯数字**。
    示例如下
    用户输入："每天平均大概是150-200单。" 月发货单量: "6000单"
    用户输入："一个月六十几单" 月发货单量: "60单"
    用户输入："一个月四十几单" 月发货单量: "50单"
    用户输入："一个月两千多单" 月发货单量: "2000单"
    用户输入："大概 十几单把" 月发货单量: "10单"
    用户输入："每个月1，2千吧" 月发货单量: "2000单"
    用户输入："冬季每天100单以上重货" 月发货单量: "3000单"
    用户输入："一个月目前应该是五六十单吧" 月发货单量: "60单"
    用户输入："6公斤的箱子，一年发个二至三千件。" 月发货单量: "250单"
    用户输入："目前200到300这个区间" 月发货单量: "300单"
    用户输入："我们一个月大概五六千" 月发货单量: "6000单"
    用户输入："月单量几十到几百。山东烟台" 月发货单量: ""
    用户输入："一天四十几单" 月发货单量: "1200单"
    用户输入："每个月几百单" 月发货单量: ""
    用户输入："几百到几千" 月发货单量: ""
    用户输入："一个月可能是几十单" 月发货单量: ""
    用户输入："上万" 月发货单量: ""
    用户输入："自主发货每天几十单" 月发货单量: ""
    用户输入："1432.95吨" 月发货单量: ""
    用户输入："10万" 月发货单量: ""
    用户输入："现在基本一个月在60公斤。" 月发货单量: ""
    用户输入："我们100单以上7.5折" 月发货单量: ""
    用户输入："全部驻点就起来金额在1000-2000 我们现在用的是顺丰快递" 月发货单量: ""
    用户输入："深圳市宝安福永街道凤凰社区岭下路" 月发货单量: ""
    用户输入："五单左右" 月发货单量: "5单"
    用户输入："2/3百件" 月发货单量: "300单"
    用户输入："正常顺丰一个月60/100之间" 月发货单量: "100单"
    用户输入："50" 月发货单量: "50单"
    用户输入："20 件！每件重量80 公斤" 月发货单量: "20单"
    用户输入："我们月快递发货量300左右" 月发货单量: "300单"
    用户输入："你先预算300单吧" 月发货单量: "300单"
    用户输入："10单左右" 月发货单量: "10单"
    用户输入："我每个月发快递估计20-30单" 月发货单量: "30单"
    用户输入："目前的话是六七千单。" 月发货单量: "7000单"
    用户输入："如果30单到100单" 月发货单量: "100单"
    用户输入："我们一个月有将近20-30w单，想跟你们合作" 月发货单量: "300000单"
    用户输入："每月发物流5-6单：1.5万到2万左右" 月发货单量: "6单"
    用户输入："1、发货地地址:福建省泉州市洛江区万安街道 2、月发货单量:三四百单吧" 月发货单量: "400单"
    用户输入："广州市海珠区石榴岗路600号，150单左右，1500～3000元内，顺丰及ems" 月发货单量: "150单"
    用户输入："平均 每月我们都有15-20单" 月发货单量: "20单"
    用户输入："一个月大概发 三四十件 5.4 公斤的货" 月发货单量: "40单"
    用户输入："日常的话50左右" 月发货单量: "50单"
    用户输入："预计每月10-20件左右吧" 月发货单量: "20单"
    用户输入："日均150-200件货" 月发货单量: "6000单" 
    用户输入："几百单" 月发货单量: "500单"
    用户输入："几千单" 月发货单量: "5000单"
    用户输入："几十单" 月发货单量: "50单"
    用户输入："每个月发货大概上万单" 月发货单量: "10000单"
    用户输入："每个月发货大概上千单" 月发货单量: "1000单"
    """)
        elif collect_info['col_name'] == '月物流费用':
            info_check_laws.append(
                f"""
    {index}.你接着分析User在对话历史当中是否提供了User的{collect_info['value']}的信息，若User提供了{collect_info['value']}的信息，则需要判断User提供的{collect_info['value']}信息是否包含体现数值大小的信息，若不包含体现数值大小的信息则将{collect_info['col_name']}字段的值设置为空字符串，若包含体现数值大小的信息则需要判断User提供的{collect_info['value']}的信息是否为一个数字范围，若是则将数字范围的最大值转化成单位为元的阿拉伯数字格式的数值，否则将User提供的{collect_info['value']}信息转化为单位为元的阿拉伯数字格式的数值，\"{collect_info['col_name']}\"字段对应的值修改为该数值。
    示例如下：
    用户输入："几万块" 分析:"对于大致范围的描述，取中间值，即50000" 月物流费用: "50000元"
    用户输入："2千到3千块" 分析: "2000到3000的中间是2500" 月物流费用: "2500元"
    用户输入："2百多万" 分析: "取边界，2000000" 月物流费用: "2000000元"
    用户输入："不到3000块" 分析: "取边界，3000元" 月物流费用: "3000元"
    """)

        elif collect_info['col_name'] == '产品重量':
            info_check_laws.append(
                f"{index}.你接着分析User在对话历史当中是否提供了User的{collect_info['value']}的信息，若User提供了{collect_info['value']}的信息，则需要判断User提供的{collect_info['value']}信息是否包含体现数值大小的信息，若不包含体现数值大小的信息则将{collect_info['col_name']}字段的值设置为空字符串，若包含体现数值大小的信息则需要判断User提供的{collect_info['value']}的信息是否为一个数字范围，若是则将数字范围的最大值转化成单位为公斤的阿拉伯数字格式的数值，否则将User提供的{collect_info['value']}信息转化为单位为公斤的阿拉伯数字格式的数值，\"{collect_info['col_name']}\"字段对应的值修改为该数值。\n")
        elif collect_info['col_name'] == '发货地地址':
            info_check_laws.append(
                f"""
    {index}.你需要接着分析在对话历史当中User是否提供了具体的发货地地址信息，若在对话历史当中User提供的信息没有包含具体的发货地地址信息则将{collect_info['col_name']}字段的值设置为空字符串，若User只是提及修改{collect_info['col_name']}的信息但没提供具体的地址则将{collect_info['col_name']}对应字段的值设为空字符串，若在对话历史当中User提供的信息包含有具体的发货地地址信息则将\"{collect_info['col_name']}\"字段对应的值修改为该具体的地址信息。\n
    注意：为了确保我们收集的足够可靠，在历史对话中用户可能提到了不够详细的省市信息，客服追问后用户可能提供的是区县等信息，你需要将这些信息结合起来。
    示例如下:
    user: "从北京市海淀区学院路37号发到深圳市南山区" 
    发货地地址:"北京市海淀区学院路37号"

    user: "北京市亦庄经济开发区科创十一街发货" 
    发货地地址:"北京市亦庄经济开发区科创十一街"
    """)
        elif collect_info['col_name'] == '公司名称':
            info_check_laws.append(
                f""""{index}.你接着分析User在对话历史当中是否提供了User的{collect_info['value']}的信息，若User没有提供过User的{collect_info['value']}的信息则将{collect_info['col_name']}字段的值设置为空字符串，若User提供了User的{collect_info['value']}的信息则接着判断User提供的{collect_info['value']}信息是否包含违禁词汇。若满足要求则将\"{collect_info['col_name']}\"字段对应的值修改为该值。若不符合则则将{collect_info['col_name']}字段的值设置为空字符串。
    示例如下：
    用户输入："叮1咚2呛3公司" 公司名称: "叮1咚2呛3公司"
    用户输入："三金家具" 公司名称: "三金家具"
                        """)
        # 这里不管是否正确，一律抽取。后续有判断电话号码是否正确的地方
        elif collect_info['col_name'] == '联系方式':
            info_check_laws.append(
                # f"{index}.你接着分析User在对话历史当中是否提供了User的{collect_info['value']}的信息，若User提供了{collect_info['value']}的信息，则需要判断User提供的{collect_info['value']}信息是否符合手机号11位的标准。若符合，则将\"{collect_info['col_name']}\"字段对应的值修改为User所提供的最靠近对话历史结束位置的符合要求的{collect_info['value']}的一条信息。若不符合则则将{collect_info['col_name']}字段的值设置为空字符串\n")
                f"""{index}.你接着分析User在对话历史当中（需要特别注意当我们询问联系方式后用户的回复）是否以数字字符串的形式提供了User的{collect_info['value']}的信息，若User以数字字符串的形式提供了{collect_info['value']}的信息，则将\"{collect_info['col_name']}\"字段对应的值修改为User所提供的最靠近对话历史结束位置的符合要求的{collect_info['value']}的一条信息。
    示例如下:
    assistant: 您方便提供一下贵公司的联系人和联系方式么？
    user: 黑猫警长, 798
    联系方式: 798
                        """)
        else:
            info_check_laws.append(
                f"{index}.你接着分析User在对话历史当中是否提供了User的{collect_info['value']}的信息，若User提供了{collect_info['value']}的信息，则接着判断User是否是在表示{collect_info['value']}内容有错误但未给出修正后的值，若User并没有给出具体的修正后的值{collect_info['value']}内容，则将\"{collect_info['col_name']}\"字段对应的值设置为空字符串，若User给出了具体的修正后的{collect_info['value']}的信息则将\"{collect_info['col_name']}\"字段对应的值修改为User所提供的{collect_info['col_name']}信息。\n")

    # 将提示词列表拼接成字符串并返回
    return '\n'.join(info_check_laws)


def gen_ask_info_reply(customer_info: dict, gender_type: str) -> str:
    """
    生成询问客户信息的话术内容

    Args:
        customer_info: 客户信息
        gender_type: 客户的性别

    Returns:
        询问客户信息的话术内容
    """
    ask_infos = gen_ask_infos(customer_info)
    call = "先生" if gender_type == "男" else ("女士" if gender_type == "女" else "老板")
    reply = f"{call}您好，请您提供一下{'、'.join(ask_infos)}这些信息"
    return reply


def gen_ask_infos(customer_info: dict) -> list:
    """
    构造当前需要询问客户的信息

    Args:
        customer_info: 当前已经收集到的客户信息

    Returns:
        当前需要询问客户的信息
    """
    infos = ["联系人", "联系方式", "发货地地址", "公司名称"]
    ask_infos = [info for info in infos if customer_info.get(info, "") == ""]
    return ask_infos


def get_conclude_info(customer_info) -> str:
    """
    汇总并加密当前类中的key_values数据，生成确认信息的字符串。

    遍历key_values字典，将非空的键值对格式化为有序列表的形式，并附加到确认信息字符串中。
    最后调用encrypt_conversation方法对生成的确认信息字符串进行加密。

    Returns:
        str: 加密后的确认信息字符串。

    """
    conclude_info = ''  # 初始化确认信息字符串
    index = 1  # 初始化列表索引
    keys_of_interest = ["公司名称", "联系人", "联系方式", "发货地地址"]
    # 遍历字典，为每个非空的键值对生成格式化字符串并添加到确认信息中
    for key, value in customer_info.items():
        value = value if isinstance(value, str) else value.get('value', '')
        if key in keys_of_interest and value != '':
            conclude_info += f"{index}. {key}: {value}{MAP_KEY_UNIT.get(key, '')}\n"  # 将键值对格式化为有序列表项
            index += 1  # 列表索引递增
        elif key in keys_of_interest and value == '':
            conclude_info += f"{index}. {key}: 暂无\n"
            index += 1  # 列表索引递增

    # 使用encrypt_conversation方法加密确认信息，并返回加密后的结果
    return conclude_info


def get_conclude_info_num(customer_info):
    """
    获取
    Returns:

    """
    return len([k for k, v in customer_info.items()])


def question_reply_prompt(is_reply_question: bool) -> str:
    """
    根据是否能够回答问题，生成对应的回复提示。

    Args:
        is_reply_question (bool): 是否能够回答问题的标识。

    Returns:
        str: 对应的回复提示。
    """
    # 如果能够回答问题，返回基于参考知识的解答提示
    if is_reply_question:
        return "仅根据参考知识当中的内容来解答User的疑问"
    else:
        # 如果无法回答问题，返回道歉并告知无法解答的提示
        return "向User回复不知道并道歉无法解答User的疑问和问题"


def get_collect_infos():
    """
    V2, 获取当前需要在聊天对话当中提取的关键物流信息
    @return:
    """
    return ",".join([val['col_name'] for val in COLLECT_INFO])


def concat_infos(infos: list) -> str:
    """
    将多个信息拼接成一个字符串变量

    Args:
        infos: 待拼接的信息列表

    Returns:
        完成拼接之后的信息列表
    """
    concat_signs = [",", "、", " ", ";", "；"]
    concated_info = random.choice(concat_signs).join(infos)
    return concated_info


def multiple_info_reply(infos: list) -> str:
    """
    将多条信息融合在一句回复当中返回

    Args:
        infos: 待回复的信息列表

    Returns:
        融合了多条信息的回复语句
    """
    # templates = load_json_file("data/aug_data/mutilpe_info_reply_templates.json")
    random.shuffle(infos)
    if len(infos) <= 1:
        return infos[0]
    elif len(infos) <= 2:
        connections = [" ", ",", "、", ";"]
        connection = random.choice(connections)
        return connection.join(infos)
    else:
        connections = [" ", ",", "、", "；", ";", " \n "]
        connection = random.choice(connections)
        return connection.join(infos)


def random_data_type(train_ratio: float, valid_ratio: float, test_ratio: float) -> str:
    """
    根据训练集、验证集和测试集的比例按照相应的概率选择对应的数据类型

    Args:
        train_ratio: 训练集数据权重
        valid_ratio: 验证集数据权重
        test_ratio: 测试集数据权重

    Returns:
        数据类型
    """
    if train_ratio <= 0 or valid_ratio <= 0 or test_ratio <= 0:
        raise ValueError(f"the value of the train_ratio, valid_ratio, test_ratio must be larger than 0")
    train_ratio_norm = train_ratio / (train_ratio + valid_ratio + test_ratio)
    valid_ratio_norm = valid_ratio / (train_ratio + valid_ratio + test_ratio)
    v = random.random()
    if v < train_ratio_norm:
        return 'train'
    elif v < (train_ratio_norm + valid_ratio_norm):
        return 'valid'
    else:
        return 'test'


def get_customer_info(customer_info):
    results = {}
    for k,v in customer_info.items():
        if v == "":
            results[k] = ""
        elif not v['is_valid']:
            results[k] =  "错误需要重新提供"
        else:
            results[k] = v
    return results


def get_provided_contact_info(customer_info, is_valid_phone_number) -> str:
    """
    获取当前User所提供的联系方式的状态
    @return:当前User所提供的联系方式的状态
    """
    if not is_valid_phone_number and isinstance(customer_info.get("联系方式"), dict):
        return "提供了错误的手机号"
    elif customer_info.get("联系方式", "") == "":
        return "还未提供手机号"
    else:
        return "已经提供了正确的手机号"


def gen_reminder_correct_phone_number(is_valid_phone_number: bool) -> str:
    """
    生成提醒User提供正确手机号的提示语
    @return:提醒User提供正确手机号的提示语
    """
    if not is_valid_phone_number:
        return "感谢您提供的手机号，但手机号看起来是错误的，辛苦您再能否再给一个正确的手机号?"
    else:
        return "空"


def get_last_different_stage(current_chat_stage: str, messages: list):
    """
    获取在当前的对话过程当中，与当前对话阶段不同的前一个阶段
    Args:
        current_chat_stage:
        messages:

    Returns:

    """
    for i in range(len(messages)):
        if messages[len(messages) - i - 1]['original_chat_stage'] != current_chat_stage:
            return messages[len(messages) - i - 1]['updated_chat_stage']
    return current_chat_stage


def trim_string(s, signal=('{', '}')) -> str:
    """
    去除字符串`s`首尾的无关内容。

    参数:
    s (str): 需要处理的字符串。
    signal (tuple, 可选): 两个字符串组成的元组，分别表示要查找的开始和结束信号。默认值为`('{', '}')`。

    返回:
    str: 处理后的字符串，如果未找到开始或结束信号，则返回空字符串。
    """
    # 查找第一个开始信号的索引
    start_index = s.find(signal[0])
    # 如果未找到指定的开始信号，尝试查找默认的'{'
    if start_index == -1:
        start_index = s.find('{')
        if start_index == -1:
            return ""

    # 查找最后一个结束信号的索引
    end_index = s.rfind(signal[1])
    # 如果未找到指定的结束信号，尝试查找默认的'}'
    if end_index == -1:
        end_index = s.find('}')
        if end_index == -1:
            return ""

    # 返回裁剪后的字符串
    return s[start_index:end_index + len(signal[1])].replace("{{", "{").replace("}}", "}")


def output_json_data(json_reply: str) -> dict:
    """
    将修正后的JSON字符串转换为字典格式输出。

    参数:
    json_reply: str - 需要修正并转换的JSON字符串。

    返回:
    dict - 转换后的字典对象。

    注意:
    该函数将JSON字符串中的特定标记替换为正确的JSON括号，
    然后尝试解析字符串为字典。如果解析失败，返回一个空字典。
    """
    # 替换JSON字符串中的特殊标记为正确的括号
    try:
        # 尝试将修正后的字符串解析为字典
        data = json_reply.replace("\'","\"")
        left_num = data.count('{')
        right_num = data.count('}')
        if left_num != right_num:
            data = data+'}' if left_num > right_num else '{'+data
        data = json.loads(data)
    except Exception as e:
        # 如果解析失败，则返回一个空字典
        warnings.warn(f"json 解析识别 {e}")
        data = {}

    return data


def save_data_json(file_path: str, save_data: Any):
    with open(file_path, 'w', encoding='utf-8') as json_file:
        json.dump(save_data, json_file, ensure_ascii=False, indent=4)
        json_file.close()


def fix_json_vals(file_path: str, vals: dict) -> None:
    """修改指定json文件当中的数据

    Args:
        file_path (str): 指定的json文件路径
        vals (dict): 当前需要修改和增加的字典数据
    """
    if not os.path.exists(file_path):
        save_data_json(file_path, vals)
    else:
        original_vals = load_json_file(file_path)
        original_vals.update(vals)
        save_data_json(file_path, original_vals)


def get_last_user_reply(messages: list, user_sign: str = 'user') -> str:
    """
    获取用户的最后一句反馈

    Args:
        user_sign: 用户的角色标识
        messages: 对话历史数据列表

    Returns:
            用户的最后一句回复
    """
    for i in range(len(messages)):
        if (messages[len(messages) - i - 1]['role']).lower() == 'customer':
            return messages[len(messages) - i - 1]['content']
    return ""


def merge_json(json_source: dict, json_target: dict):
    """
    合并两个字典数据

    Args:
        json_source: 源字典数据
        json_target: 目标字典

    Returns:
            完成合并后的字典数据
    """
    for k, v in json_target.items():
        if isinstance(v, dict):
            if k not in json_source:
                json_source[k] = {}
            merge_json(json_source[k], json_target[k])
        elif isinstance(v, list):
            if k not in json_source:
                json_source[k] = []
            json_source[k].extend(json_target.get(k, []))
        elif isinstance(v, str):
            if k not in json_source:
                json_source[k] = v
        else:
            if k not in json_source:
                json_source[k] = 0
            json_source[k] += json_target.get(k, 0)


def weight_choice(candidates: dict) -> str:
    """
    从candidates候选集当中按照权重选择候选者

    Args:
        candidates: 候选集

    Returns:
        被选目标
    """
    keys = list(candidates.keys())
    values = [candidates.get(k) for k in keys]
    return random.choices(keys, weights=values, k=1)[0]


def plot_box_fig(results: dict, x_title: str = 'x', y_title: str = 'y', title: str = '', rotation=0):
    """
    2024年8月30日
    将results当中的相应角色及其对应的所有数据绘画成箱形图

    Args:
        rotation: 标签的旋转角度
        title: 图的标题名
        results: 待生成绘画结果的数据
        x_title: x轴坐标系名称
        y_title: y轴坐标系名称
    Returns:
        无
    """
    base_color = "#000000"
    numbers = [v for v in results.values()]
    titles = [k[-15:] for k in results.keys()]
    box = plt.boxplot(numbers,
                      boxprops={'color': base_color},
                      whiskerprops={'color': base_color},
                      capprops={'color': base_color},
                      medianprops={'color': base_color},
                      patch_artist=True)
    # 箱体的颜色
    for patch in box['boxes']:
        patch.set_facecolor("#E2231A")
    # 画x轴的标签
    plt.xticks(list(range(1, len(titles) + 1)), titles)
    # 坐标系名称
    plt.xlabel(x_title, fontsize=5)
    plt.ylabel(y_title, fontsize=16)
    plt.title(title)
    plt.xticks(rotation=rotation)
    plt.show()


def compare_sub_dict(dict_a: dict, dict_b: dict, check_columns: list = None) -> tuple:
    count = 0
    correct_num = 0
    for key, val in dict_a.items():
        if isinstance(val, dict):
            tmp_count, tmp_correct_num = compare_sub_dict(dict_a.get(key, {}), dict_b.get(key, {}), check_columns)
            count += tmp_count
            correct_num += tmp_correct_num
        else:
            count += 1
            correct_num += 1 if str(dict_a.get(key, -1)) == str(dict_b.get(key, -9)) else 0
    return count, correct_num


def compare_dict(dict_a: dict, dict_b: dict, check_columns: list = None) -> float:
    count = 0
    correct_num = 0
    for key, val in dict_a.items():
        if isinstance(val, dict):
            tmp_count, tmp_correct_num = compare_sub_dict(dict_a.get(key, {}), dict_b.get(key, {}), check_columns)
            count += tmp_count
            correct_num += tmp_correct_num
        elif check_columns is None or key in check_columns:
            count += 1
            correct_num += 1 if str(dict_a.get(key, -1)) == str(dict_b.get(key, -9)) else 0
    return correct_num / count if count > 0 else 0


def generate_china_mobile_number():
    # 常见的手机号开头
    prefixes = ['130', '131', '132', '133', '134', '135', '136', '137', '138', '139',
                '150', '151', '152', '153', '155', '156', '157', '158', '159',
                '170', '171', '172', '173', '175', '176', '177', '178', '179',
                '180', '181', '182', '183', '184', '185', '186', '187', '188', '189',
                '198', '199']
    
    # 随机选择一个前缀
    prefix = random.choice(prefixes)
    
    # 生成剩余的8位数字
    suffix = ''.join(random.choices('0123456789', k=8))
    
    # 拼接成完整的手机号
    mobile_number = prefix + suffix
    return mobile_number


def find_last_index(lst, value):
    # 反向遍历列表
    for i in range(len(lst) - 1, -1, -1):
        if lst[i] == value:
            return i
    return -1  # 如果值不在列表中


def get_timestamp():
    """
    获取当前的时间戳
    Returns:
            当前的时间戳
    """
    return datetime.now().strftime("%Y%m%d%H%M%S")


def generate_random_string(length=30):
    """生成指定长度的随机字符串"""
    # 定义可用字符集，包括字母和数字
    characters = string.ascii_letters + string.digits
    # 随机选择字符并组合成字符串
    random_string = ''.join(random.choice(characters) for _ in range(length))
    return random_string