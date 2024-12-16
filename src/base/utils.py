import copy
import json
import hmac
import time
import random
import base64
import hashlib
import requests
import warnings
from functools import wraps
from itertools import chain, combinations


def store_result_in_attribute(attribute_name: str):
    """
    Decorator that stores the result of the decorated method in an attribute of the class
    instance.

    If the attribute already exists, a warning is issued.

    Args:
        attribute_name (str): The name of the attribute to store the result in.

    Returns:
        Callable: A decorator function.
    """

    def decorator(func):
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            if hasattr(self, attribute_name):
                warnings.warn(f"Attribute '{attribute_name}' already exists in '{self.__class__.__name__}' "
                              f"and will be overwritten.", UserWarning)
            result = func(self, *args, **kwargs)
            if attribute_name == 'salesperson_names':
                pass
            setattr(self, attribute_name, result)
            return result

        return wrapper

    return decorator


def check_results_columns(columns: list):
    """
    Check whether the return result of the decorated method is of dictionary type and whether the dictionary contains
    the specified field

    Args:
        columns: Fields that must be included in the return result

    Returns:
        Callable: A decorator function.
    """

    def decorator(func):
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            results = func(self, *args, **kwargs)
            if not isinstance(results, dict):
                raise ValueError(f"{func.__name__}必须返回{dict.__name__}类型的返回结果")
            lack_cols = [col for col in columns if col not in results]
            if len(lack_cols) > 0:
                raise ValueError(f"{func.__name__}的返回结果缺少{','.join(lack_cols)}字段")
            return results

        return wrapper

    return decorator


def then_gen_module_stage_relations(func):
    """
    After the decorated method is executed, execute the gen_module_stage-relations method to build the relationships
    between the dialogue phase and the thinking module, trigger module, and query module, respectively

    Args:
        func: 被装饰的方法

    Returns:
        Callable: A decorator function.
    """

    @wraps(func)
    def wrapper(self, *args, **kwargs):
        # 执行被装饰的函数
        result = func(self, *args, **kwargs)
        # 打印 self.think_modules
        self.gen_module_stage_relations("think_modules", "reply_think_modules")
        self.gen_module_stage_relations("trigger_modules", "reply_trigger_modules")
        self.gen_module_stage_relations("query_modules", "reply_query_modules")
        return result

    return wrapper


def return_type_must_be(return_type: type):
    """
    Decorator that enforces the return type of the decorated method.

    Args:
        return_type (type): The expected return type of the decorated method.

    Returns:
        Callable: A decorator function.
    """

    def decorator(func):
        def wrapper(*args, **kwargs):
            result = func(*args, **kwargs)
            if not isinstance(result, type) and not isinstance(result, return_type) and result is not None:
                raise ValueError(f"Function {func.__name__} must return {return_type.__name__}, "
                                 f"not {type(result).__name__}")
            if isinstance(result, type) and not issubclass(result, return_type) and result is not None:
                raise ValueError(f"Function {func.__name__} must return {return_type.__name__}, "
                                 f"not {type(result).__name__}")
            return result

        return wrapper

    return decorator


def then_call_process_query_results(method):
    """
    Decorates a method to process its inference results into a business-specific format.

    This decorator enhances a method by adding a post-execution step that processes the method's
    inference results. The processing is aimed at transforming the results into a format that meets
    specific business requirements. It leverages the `process_inference_results` method of the same
    class to perform this transformation. The decorator allows for seamless integration of result
    processing within the method's workflow, ensuring that the output directly aligns with business
    needs.

    Args:
        method (Callable): The method to be decorated, expected to produce inference results.

    Returns:
        Callable: A wrapper function that, upon invocation, executes the original method to generate
        inference results, processes these results into the desired business format using the class's
        `process_inference_results` method, and returns the processed results.
    """

    def wrapper(self, *args, **kwargs):
        # Execute the decorated method and store its inference results.
        result = method(self, *args, **kwargs)
        # Process the inference results using the class's `process_inference_results`
        # method. The processing is designed to transform the results into a format
        # that meets specific business requirements. Additional arguments can be passed
        # to tailor the processing as needed.
        result = self.process_query_results(query_content=result[0], query_results=result[1])
        # Return the processed results, now in a format aligned with business needs.
        return result

    return wrapper


def async_then_call_process_query_results(method):
    """
    Decorates a method to process its inference results into a business-specific format.

    This decorator enhances a method by adding a post-execution step that processes the method's
    inference results. The processing is aimed at transforming the results into a format that meets
    specific business requirements. It leverages the `process_inference_results` method of the same
    class to perform this transformation. The decorator allows for seamless integration of result
    processing within the method's workflow, ensuring that the output directly aligns with business
    needs.

    Args:
        method (Callable): The method to be decorated, expected to produce inference results.

    Returns:
        Callable: A wrapper function that, upon invocation, executes the original method to generate
        inference results, processes these results into the desired business format using the class's
        `process_inference_results` method, and returns the processed results.
    """

    async def wrapper(self, *args, **kwargs):
        # Execute the decorated method and store its inference results.
        result = await method(self, *args, **kwargs)
        # Process the inference results using the class's `process_inference_results`
        # method. The processing is designed to transform the results into a format
        # that meets specific business requirements. Additional arguments can be passed
        # to tailor the processing as needed.
        result = self.process_query_results(query_content=result[0], query_results=result[1])
        # Return the processed results, now in a format aligned with business needs.
        return result

    return wrapper


def run_gen_query_content_first(func):
    """
    在执行知识库查询操作前，先调用gen_query_content方法构造出待查询的字段内容信息，然后将该内容作为查询的字段
    进行查询并获取相应的查询结果
    Args:
        func: 被装饰的方法

    Returns:
        被装饰后的方法
    """

    @wraps(func)
    def wrapper(self, *args, **kwargs):
        # 在执行被装饰的方法前先执行 self.gen_query_content
        query_fields = self.gen_query_params(*args, **kwargs)
        # 执行被装饰的方法
        return func(self, **query_fields)

    return wrapper


def check_selected_trigger_available(func):
    """
    检查触发器选择函数所输出返回的触发器是否合法

    Args:
        func: 被装饰的方法

    Returns:
        装饰后的方法
    """

    def wrapper(self, *args, **kwargs):
        try:
            result = func(self, *args, **kwargs)
        except:
            pass
        # chat_stage = args[0] if len(args) > 1 else kwargs.get('original_chat_stage')
        # if result not in getattr(self, 'reply_trigger_modules').get(chat_stage, []):
        #     raise ValueError(f"{result} not exists in {getattr(self, 'reply_trigger_modules').get(chat_stage, [])}")
        return result

    return wrapper


def prevent_parameters_altered(func):
    """
    防止输入到当前方法当中的参数的取值被篡改

    Args:
        func: 被装饰的函数

    Returns:
        装饰后的函数
    """

    @wraps(func)
    def wrapper(self, *args, **kwargs):
        # 深拷贝所有位置参数和关键字参数
        args_copy = copy.deepcopy(args)
        kwargs_copy = copy.deepcopy(kwargs)
        # if isinstance(self, MultiInfoTriggerModule):
        if self.__class__.__name__ == 'MultiInfoTriggerModule':
            kwargs_copy['info_modules'] = getattr(self, 'info_modules')
        # 调用被装饰的方法，并传入深拷贝的参数
        return func(self, *args_copy, **kwargs_copy)

    return wrapper


def convert_results_2_args(params: list):
    """
    被装饰的函数所返回的结果按照params的顺序转换成位置传参的方式返回结果

    Args:
        params:
            参数列表
    Returns:
        装饰后的函数
    """

    def decorator(func):
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            result = func(self, *args, **kwargs)
            results = tuple([result.get(p) for p in params])
            return results

        return wrapper

    return decorator


def then_run_specified_method(method):
    """
    被装饰的方法在执行后会触发执行method方法
    Args:
        method: 被装饰的方法在执行后执行的方法

    Returns:
        被装饰后的方法
    """

    def decorator(func):
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            result = func(self, *args, **kwargs)
            getattr(self, method)()
            return result

        return wrapper

    return decorator


def all_subsets(lst):
    # chain.from_iterable is used to flatten the list of combinations
    results = list(chain.from_iterable(combinations(lst, r) for r in range(len(lst) + 1)))
    results = [sorted(list(v)) for v in results]
    return results


def then_call_initialize_customer_info(func):
    """
    稍后调用构建客户信息的方法并进行统计
    Args:
        func: 只能用于装饰 _gen_initialized_customer_info 方法

    Returns:
        被装饰后的 _gen_initialized_customer_info 方法
    """

    def wrapper(self, trigger_modules, statistic_results, is_urgent, urgent_trajectory, statistic_results_total):
        recommended_customer_info = func(self, trigger_modules, statistic_results,
                                         is_urgent, urgent_trajectory, statistic_results_total)
        customer_info = self.gen_initialized_customer(trigger_modules, recommended_customer_info)
        if 'customer' not in statistic_results:
            statistic_results['customer'] = {}
        key = ",".join(
            sorted(v for v in list(customer_info.keys()) if customer_info.get(v, "") != ""))
        if key in statistic_results['customer']:
            statistic_results['customer'][key] += 1
        else:
            statistic_results['customer'][key] = 1
        return customer_info

    return wrapper


def then_call_select_trigger(func):
    """
    稍后执行触发器选择方法
    Args:
        func: 被装饰的方法

    Returns:
        装饰后的方法
    """

    def wrapper(self, *args, **kwargs):
        recommended_trigger = func(self, *args, **kwargs)
        kwargs['recommended_trigger'] = recommended_trigger
        kwargs.pop('statistic_results')
        result = self.select_trigger(*args, **kwargs)
        return result

    return wrapper


def chat_robot(query, message_str, topk):
    json_data = {
        'query': query,
        'messages': message_str,
        'top_k': topk
    }
    json_data = json.dumps(json_data)
    url = "http://rankrag.jd.com/retrievel"
    try:
        response = requests.post(url, data=json_data, headers={'Content-Type': 'application/json'}).json()
        result = []
        for item in response['rag_knowledge']['retrievel_results']:
            result.append(item['content'])
        return result
    except:
        return []
    
def hmac_sha1(message, key):
    result = hmac.new(key.encode("utf-8"), message.encode("utf-8"), hashlib.sha1)
    return result.digest()

def gen_sign(text, secret_key):
    try:
        key = base64.b64encode(hmac_sha1(text, secret_key)).decode("utf-8")
        return key
    except Exception as ex:
        print(f"签名异常:{ex}")

def do_sign(body, secret_key):
    timestamp = int(time.time() * 1000)
    body["timestamp"] = timestamp
    body["accessTarget"] = "defenseV2"
    if 'plainText' not in body or not body['plainText']:
        body['plainText'] = body['content']
    text = "&".join(
        [k + "=" + str(body[k]) for k in ["accessKey", "accessTarget", "requestId", "timestamp", "plainText"]])
    sig = gen_sign(text, secret_key)
    body['signature'] = sig
    return body

def request(url, accessSecret, body):
    body = do_sign(body, accessSecret)
    response = requests.post(url, data=json.dumps(body), headers={'Content-Type': 'application/json'})
    return response

def llmsec_entry(content, user2robot=True, robot_name='robot1', customer_id='user123456'):
    """
        Entry function for LLMSEC API.

        Args:
        content (str): Content of the message.
        user2robot (bool): Indicates if message is from user to robot.
        robot_name (str): Name of the robot.
        customer_id (str): Customer ID.

        Returns:
        bool: Indicates risk message type.
    """

    # Set URL and access secret
    # 预发
    url = 'http://pre-llmsec-entry.jd.local/llmsec/api/defense/v2/JDL_QWZS_001'
    # 正式
    url = 'http://llmsec-entry.jd.local/llmsec/api/defense/v2/JDL_QWZS_001'
    accessSecret = '4ab80123-1234-4732-a294-abc75a3bad35'

    # Determine message direction and roles
    if user2robot:
        fromId = customer_id
        fromRole = 'user'
        toId = robot_name
        toRole = 'robot'
        sessionId = customer_id
    else:
        fromId = robot_name
        fromRole = 'robot'
        toId = customer_id
        toRole = 'user'
        sessionId = customer_id

    # Construct message body
    body_str = {
        "accessKey": "JDL_QWZS_001",
        "businessType": "toC",
        "content": content,
        "contentType": "text",
        "messageInfo": {
            "ext": {},
            "fromId": fromId,
            "fromRole": fromRole,
            "messageId": 12,
            "sessionId": sessionId,
            "toId": toId,
            "toRole": toRole
        },
        "plainText": "",
        "requestId": '4ab80123-1234-4732-a294-abc75a3bad35',
        "responseMode": "sync",
        "signature": "",
        "timestamp": 1715217074620
    }

    if len(content)==0:
        return True

    # Custom keyword filtering for security
    for item in ['晋升机制', '销售计提']:
        if item in content:
            return False

    body = body_str
    response = request(url, accessSecret, body)
    response = json.loads(response.text)
    riskMessageType = True
    try:
        if 'data' in response.keys() and len(response['data'])>0 and 'riskCode' in response['data'][0].keys():
            if response['data'][0]['riskCode'] == 0 or response['data'][0]['riskMessage'] in ['辱骂']:
                riskMessageType = True
            elif response['data'][0]['riskMessage'] in ['涉政', '暴恐', '涉黄', '涉赌', '提示词注入', '泄漏公司商业秘密', '其他商业违法违规', '侵害他人隐私权']:
                print(response['data'][0]['riskMessage'])
                riskMessageType = False
    except:
        pass
    return riskMessageType


def weighted_random_choice(d):
    # 将权重转换为累积分布
    total = sum(d.values())
    cum_weights = [0] * (len(d) + 1)
    for i, (k, v) in enumerate(d.items()):
        cum_weights[i+1] = cum_weights[i] + v / total

    # 生成随机数并找到对应的键
    r = random.random()
    for i, w in enumerate(cum_weights[1:]):
        if r < w:
            return list(d.keys())[i]