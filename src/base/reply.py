from abc import ABC, abstractmethod, ABCMeta
from src.base.utils import convert_results_2_args
from src.base.utils import then_run_specified_method
from src.base.utils import store_result_in_attribute, check_results_columns, prevent_parameters_altered


class _DecorateAllMethods(type):
    """A metaclass that decorates all methods of a subclass.

    This metaclass iterates over all attributes of a class being created. If an attribute is a callable
    (i.e., a method), it checks if the method is overriding a method from its base classes. If it is,
    and if the method name matches specific criteria, it applies a decorator to the method. This approach
    ensures that methods overriding abstract methods still retain the intended decorators from the superclass.
    """

    def __new__(mcs, name, bases, dct):
        # Iterate over all attributes of the class
        for attr, value in dct.items():
            # Check if the attribute is a callable (i.e., likely a method)
            if callable(value):
                is_over_write = False
                # Check if this method overrides a method from its base classes
                for base in bases:
                    if hasattr(base, attr) and getattr(base, attr) is not value:
                        is_over_write = True
                        break
                # Apply specific decorators based on the method's name and whether it overrides a base class method
                if attr == 'initialize_prompt':
                    dct[attr] = store_result_in_attribute('prompt')(value)
                elif attr == 'load_templates':
                    dct[attr] = store_result_in_attribute('templates')(value)
                elif attr == 'gen_results':
                    dct[attr] = convert_results_2_args(['prompt', 'prompt_result', 'reply', 'variables', 'label'])(
                        check_results_columns(['prompt', 'prompt_result', 'reply', 'variables', 'label'])(
                            prevent_parameters_altered(value)))
                elif attr == '__init__':
                    dct[attr] = then_run_specified_method('load_templates')(value)
                    dct[attr] = then_run_specified_method('initialize_prompt')(dct[attr])
        # Create the new class with the possibly modified dictionary of attributes/methods
        return super().__new__(mcs, name, bases, dct)


class _CombinedMeta(ABCMeta, _DecorateAllMethods):
    """
    In order to avoid conflicts caused by other classes inherited by the class that are
    not of the same origin as the primitive class, the primitive class and abstract class
    ABCMeta are merged to avoid conflicts.
    """
    pass


class ReplyModule(ABC, metaclass=_CombinedMeta):
    """
    回复模块，该模块与FastChat算法框架内的ReplyModule模块与相互对应的，当前模块能够实现依据触发器模块所触发的对话情景
    构造出符合预期的回复内容及对应于FastChat算法框架内对应的ReplyModule模块的对应提示词的执行结果。
    """

    def __init__(self, is_product_data: bool = True):
        setattr(self, 'is_product_data', is_product_data)
        pass

    @abstractmethod
    def initialize_prompt(self) -> str:
        """
        需要研发人员将其需要被微调模块对应的提示词内容填写到当前的方法中返回
        Returns:
            被微调模块对应的提示词内容
        """
        pass

    @abstractmethod
    def load_templates(self) -> dict:
        """
        导入对话回复模版数据
        Returns:
            对话模块数据  对话模版编号:对话模版列表数据
        """
        pass

    @abstractmethod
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
        """
        当前的回复模块对应的大模型执行时的真实提示词内容，对应期望大模型输出的结果，以及当前回复的结果

        Args:
            external_info: 额外信息的预留字段
            salesperson_name: 客服人员名字
            original_chat_stage: 当前客户发送对话前所在的对话阶段
            trigger: 客户发送对话所依据的对话场景触发器
            original_customer_info: 客户发送对话前的客户信息
            updated_customer_info: 客户发送对话后更新后的客户信息
            added_customer_info: 客户在最新的一句回复当中所表达的信息数据。
            messages: 当前最新的对话历史数据列表内的元素包含
                    role : 发送该对话的人的角色
                    content : 对话的内容
                    trigger : 触发器标识
                    chat_stage : 对话阶段
                    customer_info : 当时的客户信息
            initialized_customer_info: 在与客户进行对话前就已经掌握的客户信息
            current_chat_stage: 客户在发送对话后更新了的对话阶段
            knowledge_data: 依据客户发送的对话内容所查询到的知识
            reference_reply: 由触发器进行提供的参考回复内容
            is_urgent: 当前是否处于紧急输出数据的状态
            urgent_reply_label: 当前紧缺的回复模块的标签

        Returns:
                回复结果须包含
                prompt: 所有抽象占位符被替换成真实取值之后的提示词
                prompt_result: 提示词交由大模型执行后的输出结果
                reply: 适宜向客户进行回复的回复内容
        """
        pass
