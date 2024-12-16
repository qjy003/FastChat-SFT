import copy
import os
import time
import random
import threading
import numpy as np

import colorama
from tqdm import tqdm
from abc import ABC, abstractmethod, ABCMeta

from src.base.llms.utils import print_with_color
from src.base.triggers.info import InfoTriggerModule
from src.base.utils import return_type_must_be, then_gen_module_stage_relations, all_subsets, \
    then_call_initialize_customer_info, then_call_select_trigger
from src.base.utils import weighted_random_choice
from src.base.utils import store_result_in_attribute
from src.base.utils import then_run_specified_method
from src.base.utils import check_selected_trigger_available
from src.base.think import ThinkModule
from src.base.reply import ReplyModule
from src.base.trigger import TriggerModule
from src.base.query import QueryModule
from src.base.llms.multi_threads_controller import MultiThreadsController
from src.base.llms.multi_processes_controller import MultiProcessesController
from src.utils import random_data_type, save_rows_json, fix_json_vals, load_json_file, merge_json, get_timestamp
from src.utils import generate_random_string
from datetime import datetime
from typing import Any, Optional
from typing import Tuple, Dict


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
                if attr == 'initialize':
                    dct[attr] = then_gen_module_stage_relations(value)
                    dct[attr] = then_run_specified_method('load_salesperson_names')(dct[attr])
                    dct[attr] = then_run_specified_method('set_initialized_chat_stage')(dct[attr])
                elif attr == '__init__':
                    dct[attr] = then_run_specified_method('initialize')(value)
                elif attr == 'select_trigger':
                    dct[attr] = check_selected_trigger_available(value)
                elif attr == 'set_initialized_chat_stage':
                    dct[attr] = store_result_in_attribute('initialized_chat_stage')(return_type_must_be(str)(value))
                elif attr == 'load_salesperson_names':
                    dct[attr] = store_result_in_attribute('salesperson_names')(return_type_must_be(list)(value))
                elif attr == '_gen_initialized_customer':
                    dct[attr] = then_call_initialize_customer_info(value)
                elif attr == '_select_trigger':
                    dct[attr] = then_call_select_trigger(value)
                elif attr == 'gen_external_info':
                    dct[attr] = return_type_must_be(dict)(value)
                elif attr == 'load_external_data':
                    dct[attr] = return_type_must_be(dict)(value)
                # if attr == 'query':
                #     dct[attr] = run_gen_query_content_first(value)
                # Apply specific decorators based on the method's name and whether it overrides a base class method
                # if attr == 'process_query_results':
                #     dct[attr] = add_call_func_2_log(value)
        # Create the new class with the possibly modified dictionary of attributes/methods
        return super().__new__(mcs, name, bases, dct)


class _CombinedMeta(ABCMeta, _DecorateAllMethods):
    """
    In order to avoid conflicts caused by other classes inherited by the class that are
    not of the same origin as the primitive class, the primitive class and abstract class
    ABCMeta are merged to avoid conflicts.
    """
    pass


class SFTApplication(ABC, metaclass=_CombinedMeta):
    """
    微调数据产出主要的流程控制器，负责调度所有相关的模块。通过各个模块之间的配合，产出指定数量和比例的微调数据。
    """

    def __init__(self):
        self.think_modules = {}
        self.reply_modules = {}
        self.trigger_modules = {}
        self.reply_think_modules = {}
        self.reply_trigger_modules = {}
        self.query_modules = {}
        self.reply_query_modules = {}

    @abstractmethod
    def initialize(self) -> None:
        """
        导入中心控制组件当中所关联的所有相关模块
        Returns:
            无
        """
        pass

    @abstractmethod
    def select_trigger(self,
                       original_chat_stage: str,
                       messages: list,
                       original_customer_info: dict,
                       initialized_customer_info: dict,
                       salesperson_name: str,
                       external_info: dict,
                       recommended_trigger: str) -> str:
        """
        根据当前的对话阶段、对话历史数据，和初始化的用户信息选择一个对应的触发器

        Args:
            recommended_trigger: 推荐使用的触发器
            external_info: 额外信息预留字段
            salesperson_name: 客服人员的名字
            original_customer_info: 客户发送对话前的客户信息
            original_chat_stage: 当前客户发送对话前所在的对话阶段
            messages: 当前最新的对话历史数据列表内的 且列表内元素包含下面的字段信息
            initialized_customer_info: 在与客户进行对话前就已经掌握的客户信息
            recommended_trigger: 触发器建议值

        Returns:
            当前被选择的触发器的标识
        """
        pass

    @abstractmethod
    def update_chat_stage(self,
                          original_chat_stage: str,
                          trigger: str,
                          original_customer_info: dict,
                          updated_customer_info: dict,
                          messages: list,
                          initialized_customer_info: dict,
                          salesperson_name: str,
                          external_info: dict) -> str:
        """


        Args:
            external_info: 扩展信息预留字段
            salesperson_name: 模拟的客服人员的名字
            initialized_customer_info: 在与客户进行对话前就已经掌握的客户信息
            messages: 对话历史数据
                role : 发送该对话的人的角色
                content : 对话的内容
                trigger : 触发器标识
                chat_stage : 对话阶段
                customer_info : 当时的客户信息
            updated_customer_info:  客户发送对话后更新后的客户信息
            original_customer_info: 客户发送对话前的客户信息
            trigger: 客户发送对话所依据的对话场景触发器
            original_chat_stage: 当前客户发送对话前所在的对话阶段

        Returns:
            根据客户发送来的最新对话数据所定位到的对话阶段的标识
        """
        pass

    def add_think_module(self,
                         think_module: ThinkModule,
                         module_name: str,
                         white_list=None,
                         black_list=None):
        """

        Args:
            think_module: 思考模块
            module_name: 思考模块的名称标识
            white_list: 当前思考模块允许执行的对话阶段
            black_list: 当前思考模块禁止执行的对话阶段

        Returns:
            无
        """
        if black_list is None:
            black_list = []
        # if white_list is None:
        #     white_list = []
        if not isinstance(think_module, ThinkModule):
            raise ValueError(f"{think_module.__class__} not inherits from ThinkModule")
        self.think_modules[module_name] = think_module
        setattr(think_module, "reply_stages", {"white_list": white_list,
                                               "black_list": black_list})
        setattr(think_module, "module_name", module_name)

    def add_reply_module(self,
                         reply_module: ReplyModule,
                         module_name: str) -> None:
        """
        添加回复模块到当前应用当中

        Args:
            reply_module: 回复模块
            module_name: 回复模块的名称标识

        Returns:
            无
        """
        if not isinstance(reply_module, ReplyModule):
            raise ValueError(f"{reply_module.__class__} not inherits from Reply")
        self.reply_modules[module_name] = reply_module
        setattr(reply_module, "module_name", module_name)

    def add_trigger_module(self,
                           trigger_module: TriggerModule,
                           module_name: str,
                           white_list=None,
                           black_list=None) -> None:
        """
        添加触发器模块到当前的应用当中

        Args:
            trigger_module: 触发器模块
            module_name: 触发器模块的名称标识
            white_list: 触发器模块允许运行的对话阶段
            black_list: 触发器模块禁止运行的对话阶段

        Returns:
            无
        """
        if black_list is None:
            black_list = []
        # if white_list is None:
        #     white_list = []
        if not isinstance(trigger_module, TriggerModule):
            raise ValueError(f"{trigger_module.__class__} not inherits from Trigger")
        self.trigger_modules[module_name] = trigger_module
        setattr(trigger_module, "reply_stages", {"black_list": black_list,
                                                 "white_list": white_list})
        setattr(trigger_module, "module_name", module_name)
        if isinstance(trigger_module, InfoTriggerModule):
            if not hasattr(self, "customer_info_setting"):
                setattr(self, 'customer_info_setting', {})
            # self.customer_info_setting[trigger_module.info_name] = trigger_module
            getattr(self, 'customer_info_setting')[getattr(trigger_module, 'info_name')] = trigger_module

    def add_query_module(self,
                         query_module: QueryModule,
                         module_name: str,
                         white_list=None,
                         black_list=None) -> None:
        """
        添加知识查询模块到当前的应用当中

        Args:
            query_module: 知识查询模块
            module_name: 知识查询模块的名称标识
            white_list: 知识查询模块允许执行的对话阶段
            black_list: 知识查询模块禁止执行的对话阶段

        Returns:
            无
        """
        if black_list is None:
            black_list = []
        # if white_list is None:
        #     white_list = []
        if not isinstance(query_module, QueryModule):
            raise TypeError(f"{query_module.__class__} not inherits from Query")
        self.query_modules[module_name] = query_module
        setattr(query_module, "reply_stages", {"black_list": black_list,
                                               "white_list": white_list})
        setattr(query_module, "module_name", module_name)

    def gen_module_stage_relations(self,
                                   modules_attr_name: str,
                                   results_attr_name: str) -> None:
        """
        生成触发器、 思考、查询模块与对话阶段的关系数据

        Args:
            modules_attr_name: 思考/知识查询/触发器对应的模块列表变量名
            results_attr_name: 关系数据保存至的变量名

        Returns:
            无
        """
        # 处理思考模块与对话阶段之间的映射关系
        stage_modules = {}
        for module_name, module in getattr(self, modules_attr_name).items():
            if getattr(module, 'reply_stages').get("white_list") is None:
                for reply_stage in self.reply_modules.keys():
                    if reply_stage in getattr(module, 'reply_stages').get("black_list", []):
                        continue
                    stage_modules[reply_stage] = [] if reply_stage not in stage_modules else stage_modules[reply_stage]
                    stage_modules[reply_stage].append(module_name)
            else:
                for reply_stage in getattr(module, 'reply_stages').get("white_list", []):
                    if reply_stage in getattr(module, 'reply_stages').get("black_list", []):
                        continue
                    stage_modules[reply_stage] = [] if reply_stage not in stage_modules else stage_modules[reply_stage]
                    stage_modules[reply_stage].append(module_name)
        setattr(self, results_attr_name, stage_modules)

    @abstractmethod
    def gen_initialized_customer(self, trigger_modules: dict, recommended_customer_info: dict) -> dict:
        """
        生成初始化的用户信息

        Args:
            recommended_customer_info: 推荐研发直接使用的客户初始信息
            trigger_modules: 触发器模块集合

        Returns:
            获取初始化的用户信息
        """
        pass

    def _gen_initialized_customer(self,
                                  trigger_modules: dict,
                                  statistic_results: dict,
                                  is_urgent: bool,
                                  urgent_trajectory: dict,
                                  statistic_results_total: dict) -> dict:
        """
        调用用户的gen_initialized_customer接口方法考虑客户信息完整情况的均衡性

        Args:
            trigger_modules: 触发器模块
            statistic_results: 当前整体的统计结果数据
            is_urgent: 当前是否处于紧急补全数据的状态
            urgent_trajectory: 用于紧急补全数据的轨迹数据

        Returns:
            初始化的客户信息
        """

        if len(statistic_results.get('customer', {})) <= 0 and hasattr(self, 'customer_info_setting'):
            info_items = list(getattr(self, 'customer_info_setting').keys())
            statistic_results['customer'] = {",".join(v): 0 for v in all_subsets(info_items)}
        if is_urgent and urgent_trajectory:
            # 检验统计信息当中是否包含完整记录
            customer_info_items = urgent_trajectory.get('customer', "").split(",")
        elif len(statistic_results_total.get('customer', {})) <= 0 and \
                len(statistic_results['customer'].keys()) > 0:
            customer_info_items = random.choice(list(statistic_results['customer'].keys()))
        # 获取当前数量最少的一组用户信息组成方案
        elif all([v > 0 for v in statistic_results_total.get('customer', {}).values()]):
            # 随机选择一种信息状态
            if is_urgent and urgent_trajectory:
                # 倒带重播
                customer_info_items = urgent_trajectory.get('customer', "").split(",")
            elif len(statistic_results_total.get('customer', {}).keys()) > 0:
                # 均匀随机
                customer_info_items = random.choice(list(statistic_results_total.get('customer', {}).keys()))
            else:
                customer_info_items = []
        else:
            # 优先覆盖面
            customer_info_items = min(statistic_results_total['customer'],
                                      key=statistic_results_total['customer'].get).split(",")
        customer_info = {
            info: getattr(self, 'customer_info_setting').get(info).gen_data(is_valid=True)
            if info in customer_info_items else ""
            for info in getattr(self, 'customer_info_setting').keys()} if hasattr(self, 'customer_info_setting') else {}
        return customer_info

    @abstractmethod
    def load_salesperson_names(self) -> list:
        """
        设置客服人员的名称

        Returns:
            对话当中客服的名字数据
        """
        pass

    @abstractmethod
    def set_initialized_chat_stage(self) -> str:
        """
        设置初始的对话阶段

        Returns:
            初始的对话阶段标识符
        """
        pass

    @abstractmethod
    def is_end_chat(self,
                    original_chat_stage: str,
                    original_customer_info: dict,
                    messages: list,
                    initialized_customer_info: dict,
                    salesperson_name: str,
                    is_urgent: bool,
                    trajectory: list,
                    external_info: dict) -> bool:
        """
        判断当前与当前客户的交互是否结束

        Args:
            external_info: 扩展信息预留字段
            salesperson_name: 模拟的客服人员的名字
            original_chat_stage: 当前轮客户对话数据发送时对应的对话阶段
            original_customer_info: 当前轮客户对话数据发送时已经掌握的客户信息
            messages: 对话历史数据
            is_urgent: 当前是否处于紧急状态
            trajectory: 重播轨迹数据
            initialized_customer_info: 初始状态下便获取到的客户信息

        Returns:
            当前与当前客户的交互是否结束
        """
        pass

    @abstractmethod
    def gen_llm_train_data(self, prompt: str, prompt_result: str) -> Any:
        """
        转化并获取到符合训练框架数据格式的数据

        Args:
            prompt: 输入数据，即真实的提示词内容
            prompt_result: 输出结果，期望大模型执行输出的结果

        Returns:
            符合训练框架数据格式的数据
        """
        pass

    def gen_data(self, statistic_results_total: dict):
        """
        生成单个模拟客户的对话数据
        Args:
            statistic_results_total: 统计结果数据

        Returns:
            单个模拟客户的对话数据
        """
        statistic_results_total = statistic_results_total[0] if isinstance(statistic_results_total,
                                                                           tuple) else statistic_results_total
        # 生成一个半成品的模拟客户支持从中间环节介入
        statistic_results = {'frequency': {}, 'count': {},
                             'customer': {}, 'customer_module_frequency': {},
                             'trajectory': {}, 'trajectory_allocation': {}}
        satisfy_ratio = self.count_satisfy_requirements(statistic_results_total) / self.count_requirements(
            statistic_results_total, getattr(self, 'data_num')) if self.count_requirements(
            statistic_results_total, getattr(self, 'data_num')) > 0 else 0
        is_urgent = True if ((satisfy_ratio > 0.95 or getattr(self, 'speed') < 5) and random.random() > 0.3) else False
        urgent_module_info = self.get_random_urgent_module_label(getattr(self, 'data_num'),
                                                                 statistic_results_total)
        trajectory = {}
        if is_urgent:
            trajectory = self.get_trajectory(urgent_module_info, statistic_results_total)
            is_urgent = is_urgent and (trajectory is not None)
        my_info = self._gen_initialized_customer(self.trigger_modules,
                                                 statistic_results,
                                                 is_urgent,
                                                 trajectory,
                                                 statistic_results_total)
        system_info_status = self.get_info_status(my_info)
        system_info = copy.deepcopy(my_info)
        messages = []  # 对话历史数据
        salesperson_name = random.choice(getattr(self, 'salesperson_names'))
        external_info = self.gen_external_info(initialized_customer_info=copy.deepcopy(my_info),
                                               external_data=getattr(self, 'external_data'),
                                               is_urgent=is_urgent,
                                               urgent_module_info=urgent_module_info)
        external_info = {} if external_info is None else external_info
        chat_stage = self.update_chat_stage(original_chat_stage=getattr(self, 'initialized_chat_stage'),
                                            trigger='',
                                            original_customer_info=system_info,
                                            updated_customer_info=system_info,
                                            messages=messages,
                                            initialized_customer_info=system_info,
                                            salesperson_name=salesperson_name,
                                            external_info=copy.deepcopy(external_info))
        data = {"think": {}, "reply": {}}
        message_index = 0  # 轨迹序号
        if not is_urgent or not trajectory:
            trajectory_id = f"{threading.get_ident()}_{get_timestamp()}_{generate_random_string()}"
            statistic_results['trajectory'][trajectory_id] = {'customer': system_info_status,
                                                              'trajectory': []}
        while not self.is_end_chat(original_chat_stage=chat_stage,
                                   original_customer_info=my_info,
                                   messages=messages,
                                   initialized_customer_info=system_info,
                                   salesperson_name=salesperson_name,
                                   is_urgent=is_urgent,
                                   trajectory=trajectory,
                                   external_info=copy.deepcopy(external_info)):
            """
            一、选择触发器并执行
            """
            if not is_urgent or not trajectory:
                statistic_results['trajectory'][trajectory_id]['trajectory'].append({})
            # 随机选择一个当前的触发器及被触发的模型
            if is_urgent and trajectory:
                try:
                    trigger = trajectory.get('trajectory')[message_index].get('trigger')
                except:
                    raise ValueError('ddd')
            else:
                trigger = getattr(self, '_select_trigger')(original_chat_stage=chat_stage,
                                                           original_customer_info=my_info,
                                                           messages=messages,
                                                           initialized_customer_info=system_info,
                                                           salesperson_name=salesperson_name,
                                                           external_info=copy.deepcopy(external_info),
                                                           statistic_results=statistic_results_total)
                statistic_results['trajectory'][trajectory_id]['trajectory'][-1]['trigger'] = trigger
            trigger_model = getattr(self, 'trigger_modules')[trigger]

            # 情况触发器生成相应的回复结果
            satisfy_ratio = self.count_satisfy_requirements(statistic_results_total) / self.count_requirements(
                statistic_results_total, getattr(self, 'data_num')) if self.count_requirements(
                statistic_results_total, getattr(self, 'data_num')) > 0 else 0
            if getattr(self, 'speed') < 1 or satisfy_ratio > 0.95:
                external_info.update(self.get_most_urgent_module_label(statistic_results_total))
                external_info['is_urgent'] = True
            question, reply, info, label = trigger_model.gen_QA(trigger_modules=getattr(self, 'trigger_modules'),
                                                                original_chat_stage=chat_stage,
                                                                original_customer_info=copy.deepcopy(my_info),
                                                                messages=copy.deepcopy(messages),
                                                                initialized_customer_info=copy.deepcopy(system_info),
                                                                salesperson_name=salesperson_name,
                                                                is_urgent=is_urgent,
                                                                urgent_trigger_label=trajectory['trajectory'][
                                                                    message_index].get(
                                                                    'trigger_label') if (
                                                                        is_urgent and trajectory) else None,
                                                                external_info=copy.deepcopy(external_info))
            if not is_urgent or not trajectory:
                statistic_results['trajectory'][trajectory_id]['trajectory'][-1]['trigger_label'] = label
            old_my_info = copy.deepcopy(my_info)
            if isinstance(info, dict):
                my_info.update(info)
            if question is not None:
                messages.append({"role": "customer",
                                 "content": question,
                                 "trigger": trigger,
                                 "original_chat_stage": chat_stage,
                                 "customer_info": copy.deepcopy(my_info)})
            """
            二、思考模块响应并保存提示词及期望运行结果
            """
            # 思考模块执行
            for think_module_name in getattr(self, 'reply_think_modules', {}).get(chat_stage, []):
                if not is_urgent and 'think' not in statistic_results['trajectory'][trajectory_id]['trajectory'][-1]:
                    statistic_results['trajectory'][trajectory_id]['trajectory'][-1]['think'] = {}
                prompt, prompt_result, variables, label = self.think_modules.get(think_module_name) \
                    .gen_results(original_chat_stage=chat_stage,
                                 trigger=trigger,
                                 original_customer_info=old_my_info,
                                 updated_customer_info=my_info,
                                 added_customer_info=copy.deepcopy(info),
                                 messages=messages,
                                 initialized_customer_info=system_info,
                                 salesperson_name=salesperson_name,
                                 is_urgent=is_urgent,
                                 urgent_think_label=trajectory['trajectory'][message_index]['think'].get(
                                     think_module_name) if (is_urgent and trajectory) else None,
                                 external_info=copy.deepcopy(external_info))
                if not is_urgent:
                    statistic_results['trajectory'][trajectory_id]['trajectory'][-1]['think'][think_module_name] = label
                    if 'think' not in statistic_results['trajectory_allocation']:
                        statistic_results['trajectory_allocation']['think'] = {}
                    if think_module_name not in statistic_results['trajectory_allocation']['think']:
                        statistic_results['trajectory_allocation']['think'][think_module_name] = {}
                    if label not in statistic_results['trajectory_allocation']['think'][think_module_name]:
                        statistic_results['trajectory_allocation']['think'][think_module_name][label] = []
                    if trajectory_id not in statistic_results['trajectory_allocation']['think'][think_module_name][
                        label]:
                        statistic_results['trajectory_allocation']['think'][think_module_name][label].append(
                            trajectory_id)
                if getattr(self.think_modules.get(think_module_name), 'is_product_data'):
                    if think_module_name not in data["think"]:
                        data["think"][think_module_name] = {}
                    if label not in data["think"][think_module_name]:
                        data["think"][think_module_name][label] = []
                    data["think"][think_module_name][label].append(
                        {'data': self.gen_llm_train_data(prompt, prompt_result), 'variables': variables})
                self.record_frequency(chat_stage, trigger, 'think', think_module_name, statistic_results, system_info)
                for message in messages[:-1]:
                    self.record_frequency(message['original_chat_stage'],
                                          message['trigger'],
                                          'think',
                                          think_module_name,
                                          statistic_results,
                                          system_info)
                self.record_label_frequency(label,
                                            trigger,
                                            chat_stage,
                                            system_info_status,
                                            'think',
                                            think_module_name,
                                            statistic_results)
                for message in messages[:-1]:
                    self.record_label_frequency(label,
                                                message['trigger'],
                                                message['original_chat_stage'],
                                                system_info_status,
                                                'think',
                                                think_module_name,
                                                statistic_results)

            """
            三、回复模块响应并保存提示词及期望运行结果
            """
            # 知识查询模块
            knowledge_data = {k: self.query_modules.get(k).query(original_chat_stage=chat_stage,
                                                                 trigger=trigger,
                                                                 original_customer_info=old_my_info,
                                                                 updated_customer_info=my_info,
                                                                 messages=messages,
                                                                 initialized_customer_info=system_info,
                                                                 salesperson_name=salesperson_name,
                                                                 external_info=copy.deepcopy(external_info))
                              for k in self.query_modules.keys()}
            # knowledge_data = {'qiwei_database': []}

            # 更新回复的阶段
            original_chat_stage = copy.deepcopy(chat_stage)
            chat_stage = self.update_chat_stage(original_chat_stage=chat_stage,
                                                trigger=trigger,
                                                original_customer_info=old_my_info,
                                                updated_customer_info=my_info,
                                                messages=messages,
                                                initialized_customer_info=system_info,
                                                salesperson_name=salesperson_name,
                                                external_info=copy.deepcopy(external_info))
            self.record_frequency(original_chat_stage, trigger, 'reply', chat_stage, statistic_results, system_info)
            for message in messages[:-1]:
                self.record_frequency(message['original_chat_stage'],
                                      message['trigger'],
                                      'reply',
                                      chat_stage,
                                      statistic_results,
                                      system_info)
            # 更新回复模块的执行结果
            prompt, prompt_result, reply, variables, label = self.reply_modules.get(chat_stage) \
                .gen_results(original_chat_stage=original_chat_stage,
                             trigger=trigger,
                             original_customer_info=old_my_info,
                             updated_customer_info=my_info,
                             added_customer_info=copy.deepcopy(info),
                             messages=messages,
                             reference_reply=reply,
                             initialized_customer_info=system_info,
                             current_chat_stage=chat_stage,
                             knowledge_data=knowledge_data,
                             salesperson_name=salesperson_name,
                             is_urgent=is_urgent,
                             urgent_reply_label=trajectory['trajectory'][message_index]['reply'] if
                             is_urgent else None,
                             external_info=copy.deepcopy(external_info))
            if not is_urgent or not trajectory:
                statistic_results['trajectory'][trajectory_id]['trajectory'][-1]['reply'] = label
                statistic_results['trajectory'][trajectory_id]['trajectory'][-1]['reply_stage'] = chat_stage
                if 'reply' not in statistic_results['trajectory_allocation']:
                    statistic_results['trajectory_allocation']['reply'] = {}
                if chat_stage not in statistic_results['trajectory_allocation']['reply']:
                    statistic_results['trajectory_allocation']['reply'][chat_stage] = {}
                if label not in statistic_results['trajectory_allocation']['reply'][chat_stage]:
                    statistic_results['trajectory_allocation']['reply'][chat_stage][label] = []
                if trajectory_id not in statistic_results['trajectory_allocation']['reply'][chat_stage][label]:
                    statistic_results['trajectory_allocation']['reply'][chat_stage][label].append(trajectory_id)
            self.record_label_frequency(label,
                                        trigger,
                                        original_chat_stage,
                                        system_info_status,
                                        'reply',
                                        chat_stage,
                                        statistic_results)
            for message in messages[:-1]:
                self.record_label_frequency(label,
                                            message['trigger'],
                                            message['original_chat_stage'],
                                            system_info_status,
                                            'reply',
                                            chat_stage,
                                            statistic_results)
            if getattr(self.reply_modules.get(chat_stage), 'is_product_data'):
                if chat_stage not in data["reply"]:
                    data["reply"][chat_stage] = {}
                if label not in data["reply"][chat_stage]:
                    data["reply"][chat_stage][label] = []
                data["reply"][chat_stage][label].append(
                    {'data': self.gen_llm_train_data(prompt, prompt_result), 'variables': variables})
            # 模拟客户进行回复
            if len(messages) > 0:
                messages[-1]['updated_chat_stage'] = chat_stage
            messages.append({"role": "salesperson",
                             "content": reply,
                             "trigger": trigger,
                             "original_chat_stage": original_chat_stage,
                             "updated_chat_stage": chat_stage})
            message_index += 1
        return data, statistic_results

    def run(self,
            data_num: int,
            train_ratio: float,
            valid_ratio: float,
            test_ratio: float,
            batch_size: int = 10,
            folder_path: str = None):
        """
        根据指定的数据总量、训练集、验证集和测试集数据的比例，生成相应的数据

        Args:
            folder_path: 当前任务输出结果的文件夹路径
            batch_size: 数据并发生成窗口大小
            data_num: 待生成的数据总量
            train_ratio: 训练集数据量占比
            valid_ratio: 验证集数据量占比
            test_ratio: 测试集数据量占比

        Returns:
            无
        """
        # 检验训练集、验证集和测试集的数据比例之和是否为1
        setattr(self, 'data_num', data_num)
        setattr(self, 'train_ratio', train_ratio)
        setattr(self, 'valid_ratio', valid_ratio)
        setattr(self, 'test_ratio', test_ratio)
        setattr(self, 'external_data', self.load_external_data())
        if train_ratio <= 0:
            raise ValueError(f"训练集数据的比例{train_ratio}必须要大于0")
        if valid_ratio <= 0:
            raise ValueError(f"验证集数据的比例{valid_ratio}必须要大于0")
        # if test_ratio <= 0:
        #     raise ValueError(f"测试集数据的比例{test_ratio}必须要大于0")
        # 计算训练、验证、测试集比例的归一化数值
        train_ratio_norm = train_ratio / (train_ratio + valid_ratio + test_ratio)
        valid_ratio_norm = valid_ratio / (train_ratio + valid_ratio + test_ratio)
        test_ratio_norm = test_ratio / (train_ratio + valid_ratio + test_ratio)
        multi_process_controller = MultiThreadsController()
        time_stamp = datetime.now().strftime("%Y%m%d%H%M%S") if folder_path is None else folder_path.split('_')[-1]
        # 路径初始化
        folder_path = os.path.join('data/result',
                                   f"{self.__class__.__name__}_{time_stamp}") if folder_path is None else folder_path
        print_with_color(f"'保存路径':{folder_path}", color=colorama.Fore.BLUE)
        if not os.path.exists(folder_path):
            os.makedirs(folder_path)
        current_data_num = load_json_file(os.path.join(folder_path, 'record.json'))['count'] if os.path.exists(
            os.path.join(folder_path, 'record.json')) else 0
        # 生成数据
        statistic_results = load_json_file(os.path.join(folder_path, 'record.json')) if os.path.exists(
            os.path.join(folder_path, 'record.json')) else {'train': {}, 'valid': {}, 'test': {}, 'frequency': {},
                                                            'count': {}, 'speed': []}
        speeds = statistic_results.get('speed', [])
        setattr(self, 'speed', np.infty if len(speeds) <= 0 else speeds[-1].get('speed', np.infty))
        # 当前已完成的模块数
        cur_num = getattr(self, 'count_satisfy_requirements')(statistic_results)
        with tqdm(total=self.count_requirements(statistic_results, data_num, ), initial=cur_num) as pbar:
            while True:
                multi_process_controller.clear()
                data = {}
                for _ in range(batch_size):
                    multi_process_controller.append(self.gen_data, copy.deepcopy(statistic_results))
                start_time = time.time()
                results = multi_process_controller.run(batch_size=batch_size)
                end_time = time.time()
                for result in results:
                    allocated_result, statistic_result = self.allocate_results(result[0],
                                                                               statistic_results,
                                                                               train_ratio_norm,
                                                                               valid_ratio_norm,
                                                                               test_ratio_norm,
                                                                               data_num)
                    merge_json(data, allocated_result)
                    merge_json(statistic_results, statistic_result)
                    merge_json(statistic_results, result[1])
                # 数据存储
                statistic_results['count'] = current_data_num + len(results)
                current_data_num = statistic_results['count']
                fix_json_vals(os.path.join(folder_path, 'record.json'), statistic_results)
                for key, val in data.items():
                    if isinstance(val, list):
                        # save_rows_json(val, os.path.join(folder_path, f"{key}.json"))
                        val_llm = [v['data'] for v in val]
                        save_rows_json(val_llm, os.path.join(folder_path, f"{key}.json"))
                        save_rows_json(val, os.path.join(folder_path, f"{key}_vals.json"))
                    else:
                        for sub_key, sub_val in val.items():
                            for label, sub_2_val in sub_val.items():
                                for dateset, sub_3_val in sub_2_val.items():
                                    if not os.path.exists(os.path.join(folder_path, key, dateset)):
                                        os.makedirs(os.path.join(folder_path, key, dateset))
                                    # save_rows_json(sub_val, os.path.join(folder_path,key,f"{sub_key}.json"))
                                    sub_val_llm = [v['data'] for v in sub_3_val]
                                    save_rows_json(sub_val_llm, os.path.join(folder_path,
                                                                             key,
                                                                             dateset,
                                                                             f"{sub_key}_{label}.json"))
                                    save_rows_json(sub_3_val, os.path.join(folder_path,
                                                                           key,
                                                                           dateset,
                                                                           f"{sub_key}_{label}_vals.json"))
                tmp_cur_num = getattr(self, 'count_satisfy_requirements')(statistic_results)
                pbar.update(tmp_cur_num - cur_num)
                setattr(self, 'speed', (tmp_cur_num - cur_num) / ((end_time - start_time) * batch_size))
                statistic_results['speed'].append({'start': start_time, 'end': end_time, 'time': end_time - start_time,
                                                   'data_num': self.count_satisfy_requirements(statistic_results),
                                                   'speed': getattr(self, 'speed')})
                pbar.total = self.count_requirements(statistic_results, data_num)
                pbar.refresh()
                cur_num = tmp_cur_num
                # 满足条件时终止循环
                if self.check_satisfy_requirements(statistic_results,
                                                   data_num,
                                                   train_ratio_norm,
                                                   valid_ratio_norm,
                                                   test_ratio_norm):
                    break

    def allocate_results(self,
                         result: dict,
                         statistic_results: dict,
                         train_ratio: float,
                         valid_ratio: float,
                         test_ratio: float,
                         data_num: int) -> Tuple[Dict[str, list], Dict[str, dict]]:
        """
        将gen_data方法运行的结果result分配至训练集、验证集和测试集当中

        Args:
            result: gen_data方法执行返回的结果
            statistic_results: 总的统计结果
            train_ratio: 训练集数据量占比
            valid_ratio: 验证集数据量占比
            test_ratio:  测试集数据量占比
            data_num:    单个模块的数据总量要求

        Returns:
            当前gen_data方法运行结果的分配方案
        """
        train_num = int(data_num * train_ratio)
        valid_num = int(data_num * valid_ratio)
        test_num = data_num - (train_num + valid_num)
        requirements = {'train': train_num, 'valid': valid_num, 'test': test_num}
        results = {'train': [], 'valid': [], 'test': []}
        statistic_result = {'train': {}, 'valid': {}, 'test': {}}
        for module_type, module_type_data in result.items():
            for module_name, label_counts in result[module_type].items():
                for label, value in label_counts.items():
                    cur_nums = {k: statistic_results.get(k, {}).get(module_type, {}).get(module_name, {}).get(label, 0)
                                for k in
                                statistic_result.keys()}
                    # 选择空缺率最高的数据集进行添加
                    candidates = {k: cur_nums.get(k) / requirements.get(k) if requirements.get(k) > 0 else np.infty
                                  for k in statistic_result.keys()}
                    candidates = {k: v for k, v in candidates.items() if v < 1}
                    if len(candidates) <= 0:
                        continue
                    candidate = min(candidates, key=candidates.get)
                    if module_type not in results:
                        results[module_type] = {}
                    if module_name not in results[module_type]:
                        results[module_type][module_name] = {}
                    if label not in results[module_type][module_name]:
                        results[module_type][module_name][label] = {key: [] for key in candidates.keys()}
                    sample_results = None
                    if self.check_data_cover_all(statistic_results):
                        # 用户类型全面覆盖时有选择性地添加数据
                        tmp_value = value[:requirements.get(candidate) - cur_nums.get(candidate)]
                        if len(tmp_value) <= 0:
                            break
                        sample_results = random.sample(value, random.randint(1, len(tmp_value)))
                        results[candidate].extend(sample_results)
                        results[module_type][module_name][label][candidate].extend(sample_results)
                    else:
                        # 未达成时所有数据都添加
                        if len(value) <= 0:
                            break
                        sample_results = random.sample(value, random.randint(1, len(value)))
                        results[candidate].extend(sample_results)
                        results[module_type][module_name][label][candidate].extend(sample_results)
                    if module_type not in statistic_result[candidate]:
                        statistic_result[candidate][module_type] = {}
                    if module_name not in statistic_result[candidate][module_type]:
                        statistic_result[candidate][module_type][module_name] = {}
                    if label not in statistic_result[candidate][module_type][module_name]:
                        statistic_result[candidate][module_type][module_name][label] = 0
                    statistic_result[candidate][module_type][module_name][label] += len(sample_results)
        return results, statistic_result

    def check_satisfy_requirements(self,
                                   statistic_results: dict,
                                   data_num: int,
                                   train_ratio: float,
                                   valid_ratio: float,
                                   test_ratio: float) -> bool:
        """
        检验当前的数据是否满足要求

        Args:
            test_ratio:
            valid_ratio:
            train_ratio:
            statistic_results: 当前整体的统计结果
            data_num: 每个模块要求达到的数据量

        Returns:
            当前是否产出了符合预期的数据量
        """
        dataset_ratio = {'train': train_ratio, 'valid': valid_ratio, 'test': test_ratio}
        # 思考模块
        for module_name in getattr(self, 'think_modules'):
            for label in statistic_results.get('train', {}).get('think', {}).get(module_name, {}):
                for dataset in ['train', 'valid', 'test']:
                    cur_num = statistic_results.get(dataset, {}).get('think', {}).get(module_name, {}).get(label, 0)
                    if cur_num < data_num * dataset_ratio.get(dataset):
                        return False
        # 回复模块
        for module_name in getattr(self, 'reply_modules'):
            for label in statistic_results.get('train', {}).get('reply', {}).get(module_name, {}):
                for dataset in ['train', 'valid', 'test']:
                    cur_num = statistic_results.get(dataset, {}).get('reply', {}).get(module_name, {}).get(label, 0)
                    if cur_num < data_num * dataset_ratio.get(dataset):
                        return False
        # 是否覆盖所有的初始用户信息状态
        if not self.check_data_cover_all(statistic_results):
            return False
        return True

    def count_satisfy_requirements(self,
                                   statistic_results: dict) -> int:
        """
        统计当前的满足要求的模块数

        Args:
            statistic_results: 当前整体的统计结果
            train_ratio: 训练集数据占比
            valid_ratio: 验证集数据占比
            test_ratio: 测试集数据占比

        Returns:
            当前已经满足要求的模块数量
        """
        count = 0  # 当前满足的模块数目
        dataset_ratios = {'train': getattr(self, 'train_ratio'),
                          'valid': getattr(self, 'valid_ratio'),
                          'test': getattr(self, 'test_ratio')}
        # 思考模块
        for dataset in ['train', 'valid', 'test']:
            for module_name in getattr(self, 'think_modules'):
                labels = statistic_results.get(dataset, {}).get('think', {}).get(module_name, {})
                for label, label_num in labels.items():
                    count += min(label_num, getattr(self, 'data_num') * dataset_ratios.get(dataset))
        # 回复模块
        for dataset in ['train', 'valid', 'test']:
            for module_name in getattr(self, 'reply_modules'):
                labels = statistic_results.get(dataset, {}).get('reply', {}).get(module_name, {})
                for label, label_num in labels.items():
                    count += min(label_num, getattr(self, 'data_num') * dataset_ratios.get(dataset))
        return int(count)

    def count_requirements(self,
                           statistic_results: dict,
                           data_num: int) -> int:
        """
        统计当前的满足要求的模块数

        Args:
            statistic_results: 当前整体的统计结果
            data_num: 每个模块要求达到的数据量

        Returns:
            当前已经满足要求的模块数量
        """
        count = 0  # 当前满足的模块数目
        records = set()
        # 思考模块
        for module_name in getattr(self, 'think_modules'):
            for dataset in ['train', 'valid', 'test']:
                labels = statistic_results.get(dataset, {}).get('think', {}).get(module_name, {})
                for label, label_num in labels.items():
                    if f"think*{module_name}*{label}" in records:
                        continue
                    count += data_num
                    records.add(f"think*{module_name}*{label}")
        # 回复模块
        for module_name in getattr(self, 'reply_modules'):
            for dataset in ['train', 'valid', 'test']:
                labels = statistic_results.get(dataset, {}).get('reply', {}).get(module_name, {})
                for label, label_num in labels.items():
                    if f"reply*{module_name}*{label}" in records:
                        continue
                    count += data_num
                    records.add(f"reply*{module_name}*{label}")
        return count

    def get_module_num(self):
        """
        统计当前的模块总数

        Returns:
            当前的模块总数
        """
        return len(getattr(self, 'think_modules')) + len(getattr(self, 'reply_modules'))

    @staticmethod
    def record_frequency(original_chat_stage: str,
                         trigger: str,
                         triggered_module_type: str,
                         triggered_module_name: str,
                         statistic_results: dict,
                         system_info: dict) -> None:
        """
        记录触发器到被触发阶段的频率

        Args:
            original_chat_stage: 前一步的对话阶段
            trigger: 在前一对话阶段基础上选择的触发器
            triggered_module_type: 被触发的模块的类型
            triggered_module_name: 被触发的模块的标识
            statistic_results:  总体的统计结果
            system_info: 用户的初始状态信息

        Returns:
            无
        """
        if 'frequency' not in statistic_results:
            statistic_results['frequency'] = {}
        if original_chat_stage not in statistic_results['frequency']:
            statistic_results['frequency'][original_chat_stage] = {}
        if trigger not in statistic_results['frequency'][original_chat_stage]:
            statistic_results['frequency'][original_chat_stage][trigger] = {}
        if triggered_module_type not in statistic_results['frequency'][original_chat_stage][trigger]:
            statistic_results['frequency'][original_chat_stage][trigger][triggered_module_type] = {}
        if triggered_module_name not in statistic_results['frequency'][original_chat_stage][trigger][
            triggered_module_type]:
            statistic_results['frequency'][original_chat_stage][trigger][triggered_module_type][
                triggered_module_name] = 0
        statistic_results['frequency'][original_chat_stage][trigger][triggered_module_type][triggered_module_name] += 1
        if 'counts' not in statistic_results:
            statistic_results['counts'] = {}
        if original_chat_stage not in statistic_results['counts']:
            statistic_results['counts'][original_chat_stage] = {}
        if trigger not in statistic_results['counts'][original_chat_stage]:
            statistic_results['counts'][original_chat_stage][trigger] = 0
        statistic_results['counts'][original_chat_stage][trigger] += 1
        # 统计信息
        customer_info_type = ",".join(sorted([k for k, v in system_info.items() if v != ""]))
        if customer_info_type not in statistic_results['customer_module_frequency']:
            statistic_results['customer_module_frequency'][customer_info_type] = {'think': {}, 'reply': {}}
        if triggered_module_type == 'think':
            if triggered_module_name not in statistic_results['customer_module_frequency'][customer_info_type]['think']:
                statistic_results['customer_module_frequency'][customer_info_type]['think'][triggered_module_name] = 0
            statistic_results['customer_module_frequency'][customer_info_type]['think'][triggered_module_name] += 1
        else:
            if triggered_module_name not in statistic_results['customer_module_frequency'][customer_info_type]['reply']:
                statistic_results['customer_module_frequency'][customer_info_type]['reply'][triggered_module_name] = 0
            statistic_results['customer_module_frequency'][customer_info_type]['reply'][triggered_module_name] += 1

    @staticmethod
    def check_data_cover_all(statistic_results: dict) -> bool:
        """
        检查数据是否已经全面覆盖

        Args:
            statistic_results: 当前完整的统计信息

        Returns:
            数据是否已经全面覆盖
        """
        # 是否覆盖所有客户初始信息状态
        for customer_info_type, count in statistic_results.get('customer', {}).items():
            if count <= 0:
                return False
        if len(statistic_results.get('customer', {})) > 0:
            return True
        else:
            return False

    def _select_trigger(self,
                        original_chat_stage: str,
                        messages: list,
                        original_customer_info: dict,
                        initialized_customer_info: dict,
                        salesperson_name: str,
                        external_info: dict,
                        statistic_results: dict) -> str:
        """
        根据当前的对话阶段、对话历史数据，和初始化的用户信息选择一个对应的触发器

        Args:
            statistic_results: 当前各阶段触发器的触发频率
            external_info: 额外信息预留字段
            salesperson_name: 客服人员的名字
            original_customer_info: 客户发送对话前的客户信息
            original_chat_stage: 当前客户发送对话前所在的对话阶段
            messages: 当前最新的对话历史数据列表内的 且列表内元素包含下面的字段信息
            initialized_customer_info: 在与客户进行对话前就已经掌握的客户信息

        Returns:
            当前被选择的触发器的标识
        """
        initialized_customer_status = self.get_info_status(initialized_customer_info)
        trigger_freqs = {}
        chat_stage_freqs = {}
        for message in messages:
            trigger_freqs[message['trigger']] = 1 if message['trigger'] not in \
                                                     trigger_freqs else trigger_freqs[message['trigger']] + 1
            chat_stage_freqs[message['original_chat_stage']] = 1 if message['original_chat_stage'] not in \
                                                                    chat_stage_freqs else chat_stage_freqs[message[
                'original_chat_stage']] + 1
        candidates = {c: trigger_freqs.get(c, 0) for c in self.reply_trigger_modules[original_chat_stage]}
        # 选择当前数据量最低的思考模块
        # 选择当前数据差距最大的思考模块
        lowest_think_num = np.infty
        lowest_think_module = None
        for module_name in self.think_modules.keys():
            cur_num = 0
            for dataset in ['train', 'valid', 'test']:
                tmp_num = 0
                for label, label_num in statistic_results.get(dataset, {}).get('think', {}).get(module_name,
                                                                                                {}).items():
                    tmp_num += label_num
                cur_num += tmp_num / len(
                    statistic_results.get(dataset, {}).get('think', {}).get(module_name, {})) if tmp_num > 0 else 0
            if cur_num < lowest_think_num:
                lowest_think_module = module_name
                lowest_think_num = cur_num
        # 选择当前数据量最低的回复模块
        lowest_reply_num = np.infty
        lowest_reply_module = None
        for module_name in self.reply_modules.keys():
            cur_num = 0
            for dataset in ['train', 'valid', 'test']:
                tmp_num = 0
                for label, label_num in statistic_results.get(dataset, {}).get('reply', {}).get(module_name,
                                                                                                {}).items():
                    tmp_num += label_num
                cur_num += tmp_num / len(
                    statistic_results.get(dataset, {}).get('reply', {}).get(module_name, {})) if tmp_num > 0 else 0
            if cur_num < lowest_reply_num:
                lowest_reply_module = module_name
                lowest_reply_num = cur_num
        # 选择数据量最低的一个模块
        lowest_module_type = 'reply' if lowest_reply_num < lowest_think_num else 'think'
        lowest_module_name = lowest_reply_module if lowest_reply_num < lowest_think_num else lowest_think_module
        # 选择数据量最低的模块当前触发频率最高的trigger
        highest_freq = -1
        target_trigger = random.choice(list(candidates.keys()))
        # 当存在trigger还未出现时优先选择未被选择过的trigger
        if len(statistic_results.get('frequency', {})
                       .get(original_chat_stage, {}).keys()) < len(
            self.reply_trigger_modules.get(original_chat_stage, [])):
            return random.choice(list(set(self.reply_trigger_modules.get(original_chat_stage, [])) - set(
                list(statistic_results.get(original_chat_stage, {}).keys()))))
        # 选择频率最高的触发器
        if random.random() > 0.5 and self.get_satisfy_requirements_ratio(statistic_results,
                                                                         getattr(self, 'data_num')) < 0.7:
            return target_trigger
        favorite_module_info = self.get_most_urgent_module_label(statistic_results)
        if favorite_module_info is None:
            return target_trigger
        satisfy_ratio = self.count_satisfy_requirements(statistic_results) / self.count_requirements(statistic_results,
                                                                                                     getattr(self,
                                                                                                             'data_num'))
        if satisfy_ratio < 0.8 and getattr(self, 'speed') > 0.5:
            return target_trigger
        favorite_trigger = self.get_favorite_trigger(statistic_results_total=statistic_results,
                                                     module_type=favorite_module_info['module_type'],
                                                     module_name=favorite_module_info['module_name'],
                                                     module_label=favorite_module_info['module_label'],
                                                     initial_info_status=initialized_customer_status,
                                                     original_chat_stage=original_chat_stage,
                                                     messages=messages,
                                                     version='best' if (satisfy_ratio > 0.95 or
                                                                        getattr(self, 'speed') < 0.1) else 'weighted')
        # 检测期望的触发器是否以及出现过
        for message in messages:
            if message.get('original_chat_stage') == original_chat_stage and message.get('trigger') == favorite_trigger:
                return target_trigger
        return target_trigger if favorite_trigger is None else favorite_trigger

    def get_lowest_module(self, statistic_results: dict) -> Tuple[Optional[Any], str]:
        """
        获取达成情况最差的模块

        Args:
            statistic_results: 当前整体的统计信息

        Returns:
            达成情况最差的模块标识
        """
        # 选择当前数据量最低的思考模块
        lowest_think_num = np.infty
        lowest_think_module = None
        for module_name in self.think_modules.keys():
            cur_num = 0
            for dataset in ['train', 'valid', 'test']:
                cur_num += statistic_results.get(dataset, {}).get('think', {}).get(module_name, 0)
            if cur_num < lowest_think_num:
                lowest_think_module = module_name
                lowest_think_num = cur_num
        # 选择当前数据量最低的回复模块
        lowest_reply_num = np.infty
        lowest_reply_module = None
        for module_name in self.reply_modules.keys():
            cur_num = 0
            for dataset in ['train', 'valid', 'test']:
                cur_num += statistic_results.get(dataset, {}).get('reply', {}).get(module_name, 0)
            if cur_num < lowest_reply_num:
                lowest_reply_module = module_name
                lowest_reply_num = cur_num
        # 选择数据量最低的一个模块
        lowest_module_type = 'think' if lowest_reply_num < lowest_think_num else 'reply'
        lowest_module_name = lowest_think_module if lowest_reply_num < lowest_think_num else lowest_reply_module
        return lowest_module_name, lowest_module_type

    @staticmethod
    def record_label_frequency(generated_label: Any,
                               trigger: str,
                               original_chat_stage: str,
                               initialized_customer_info_status: str,
                               triggered_module_type: str,
                               triggered_module_name: str,
                               statistic_results: dict) -> None:
        """
        记录被触发模块所输出结果的标签与各个触发器对应的频率值

        Args:
            generated_label: 被触发模块的标记
            trigger: 触发器标识
            original_chat_stage: 原来的阶段
            initialized_customer_info_status: 客户的初始信息状态
            triggered_module_type: 被触发模块的类型
            triggered_module_name: 被触发模块的名称
            statistic_results: 统计信息(非全)

        Returns:

        """
        if "label_frequency" not in statistic_results:
            statistic_results["label_frequency"] = {}
        if triggered_module_type not in statistic_results["label_frequency"]:
            statistic_results["label_frequency"][triggered_module_type] = {}
        if triggered_module_name not in statistic_results["label_frequency"][triggered_module_type]:
            statistic_results["label_frequency"][triggered_module_type][triggered_module_name] = {}
        if generated_label not in statistic_results["label_frequency"][triggered_module_type][triggered_module_name]:
            statistic_results["label_frequency"][triggered_module_type][triggered_module_name][generated_label] = {}
        if initialized_customer_info_status not in \
                statistic_results["label_frequency"][triggered_module_type][triggered_module_name][generated_label]:
            statistic_results["label_frequency"][triggered_module_type][triggered_module_name][generated_label][
                initialized_customer_info_status] = {}
        if original_chat_stage not in statistic_results["label_frequency"][triggered_module_type][triggered_module_name
        ][generated_label][initialized_customer_info_status]:
            statistic_results["label_frequency"][triggered_module_type][triggered_module_name][generated_label][
                initialized_customer_info_status][original_chat_stage] = {}
        if trigger not in \
                statistic_results["label_frequency"][triggered_module_type][triggered_module_name][generated_label][
                    initialized_customer_info_status][
                    original_chat_stage]:
            statistic_results["label_frequency"][triggered_module_type][triggered_module_name][generated_label][
                initialized_customer_info_status][
                original_chat_stage][trigger] = 0
        statistic_results["label_frequency"][triggered_module_type][triggered_module_name][generated_label][
            initialized_customer_info_status][original_chat_stage][trigger] += 1

    @staticmethod
    def get_info_status(customer_info):
        """
        获取信息对应的信息状态属性
        Args:
            customer_info: 客户的信息

        Returns:
            客户的信息状态标签
        """
        info_names = [k for k, v in customer_info.items() if v != ""]
        info_names.sort()
        return ",".join(info_names)

    @staticmethod
    def get_random_urgent_module_label(required_data_num: int,
                                       statistic_results_total: dict):
        """
        随机获取当前数据仍处于短缺状态的模块的信息

        Args:
            required_data_num: 每个类别要求达到的数据量
            statistic_results_total: 整体统计信息

        Returns:
                随机抽取到的数据处于短缺状态的模块信息
        """
        urgent_modules = []
        for module_type, module_type_vals in statistic_results_total.get('train', {}).items():
            for module_name, module_vals in module_type_vals.items():
                for module_label, data_num in module_vals.items():
                    if data_num < required_data_num:
                        urgent_modules.append({'module_type': module_type,
                                               'module_name': module_name,
                                               'module_label': module_label})
        return random.choice(urgent_modules) if len(urgent_modules) > 0 else {}

    @staticmethod
    def get_most_urgent_module_label(statistic_results_total) -> dict:
        """
        获取目前数量最紧缺的模块
        Args:
            statistic_results_total:整体的统计信息

        Returns:
            最紧缺的模块及对应类别的数据
        """
        min_module_type = None
        min_module_name = None
        min_module_label = None
        min_data_num = np.infty
        for module_type, module_type_vals in statistic_results_total.get('train', {}).items():
            for module_name, module_vals in module_type_vals.items():
                for module_label, data_num in module_vals.items():
                    if data_num < min_data_num:
                        min_module_type = module_type
                        min_module_name = module_name
                        min_module_label = module_label
                        min_data_num = data_num
        if min_module_type is not None:
            return {'module_type': min_module_type,
                    'module_name': min_module_name,
                    'module_label': min_module_label}
        else:
            return None

    @staticmethod
    def get_favorable_customer_status(statistic_results_total: dict,
                                      module_type: str,
                                      module_name: str,
                                      module_label: str,
                                      version: str = 'best') -> list:
        """
        获取当前最期望生成的用户信息状态
        Args:
            statistic_results_total: 整体的统计信息
            module_type: 模块类型
            module_name: 模块名称标识
            module_label: 模块当中的类别
            version: 获取目标客户信息状态的机制

        Returns:
            最期望生成的客户状态信息
        """
        info_status_freqs = {}
        for info_status, info_status_vals in statistic_results_total.get('label_frequency', {}) \
                .get(module_type, {}) \
                .get(module_name, {}) \
                .get(module_label, {}).items():
            for chat_stage, chat_stage_vals in info_status_vals.items():
                for trigger, data_num in chat_stage_vals.items():
                    if info_status not in info_status_freqs:
                        info_status_freqs[info_status] = 0
                    info_status_freqs[info_status] += data_num
        if len(info_status_freqs) > 0 and version == 'best':
            return max(info_status_freqs, key=info_status_freqs.get).split(',')
        elif len(info_status_freqs) > 0 and version == 'weighted':
            return weighted_random_choice(info_status_freqs)
        else:
            return None

    def get_satisfy_requirements_ratio(self, statistic_results: dict, data_num: int) -> float:
        """
        计算当前数据产出任务的完成率

        Args:
            statistic_results: 当前整体的统计统计结果信息
            data_num: 每个模块每个类所要求产出的数据量

        Returns:
            达成目标要求的百分比
        """
        count = 0  # 当前满足的模块数目
        # 思考模块
        for module_name in getattr(self, 'think_modules'):
            module_count = 0
            for dataset in ['train', 'valid', 'test']:
                labels = statistic_results.get(dataset, {}).get('think', {}).get(module_name, {})
                for label, label_num in labels.items():
                    module_count += label_num
            if module_count > data_num:
                count += 1
        # 回复模块
        for module_name in getattr(self, 'reply_modules'):
            module_count = 0
            for dataset in ['train', 'valid', 'test']:
                labels = statistic_results.get(dataset, {}).get('reply', {}).get(module_name, {})
                for label, label_num in labels.items():
                    module_count += label_num
            if module_count > data_num:
                count += 1
        return count / (len(getattr(self, 'think_modules')) + len(getattr(self, 'reply_modules')))

    @staticmethod
    def get_favorite_trigger(statistic_results_total: dict,
                             module_type: str,
                             module_name: str,
                             module_label: str,
                             initial_info_status: str,
                             original_chat_stage: str,
                             messages: list,
                             version: str = 'best') -> Any:
        """
        获取最有利于当前欠缺的模块数据补全的触发器

        Args:
            statistic_results_total: 当前完整的统计信息
            module_type: 模块的类型
            module_name: 模块的名称
            module_label: 模块的内分类
            initial_info_status: 初始的客户信息状态
            original_chat_stage: 当前轮所在的对话阶段
            messages: 对话历史数据
            version: 获取触发器的模式

        Returns:
            选用的触发器
        """
        trigger_freqs = {}
        past_triggers = [m['trigger'] for m in messages]
        for trigger, data_num in statistic_results_total.get('label_frequency', {}).get(module_type, {}).get(
                module_name, {}).get(
            module_label, {}).get(initial_info_status, {}).get(original_chat_stage, {}).items():
            if trigger in past_triggers:
                continue
            if trigger not in trigger_freqs:
                trigger_freqs[trigger] = 0
            trigger_freqs[trigger] += data_num
        if len(trigger_freqs) > 0 and version == 'best':
            return max(trigger_freqs, key=trigger_freqs.get)
        elif len(trigger_freqs) > 0 and version == 'weighted':
            return weighted_random_choice(trigger_freqs)
        else:
            return None

    @staticmethod
    def get_trajectory(urgent_module_info: dict,
                       statistic_results_total: dict) -> list:
        """
        根据当前最紧缺的模块及类别数据获取当前历史对应的一条轨迹数据

        Args:
            urgent_module_info: 当前最紧缺的模块的相关信息
            statistic_results_total: 微调数据生成任务的统计信息

        Returns:
            适配于当前所需模块数据补全的轨迹数据
        """
        target_trajectory_ids = statistic_results_total.get("trajectory_allocation") \
            .get(urgent_module_info.get('module_type'), {}) \
            .get(urgent_module_info.get('module_name'), {}) \
            .get(urgent_module_info.get('module_label'), [])
        target_trajectory_id = random.choice(target_trajectory_ids) if len(target_trajectory_ids) > 0 else None

        return statistic_results_total.get('trajectory', {}) \
            .get(target_trajectory_id, []) \
            if target_trajectory_id is not None else None

    @abstractmethod
    def gen_external_info(self,
                          initialized_customer_info: dict,
                          external_data: dict,
                          is_urgent: bool,
                          urgent_module_info: dict) -> dict:
        """
        模拟生成客户对话数据时，针对某位特定的用户构造生成额外辅助信息

        Args:
            initialized_customer_info: 初始化生成的客户信息
            external_data: 外部数据
            is_urgent: 当前是否处于紧急输出微调数据的状态
            urgent_module_info: 当前紧急输出的目标模块的信息

        Returns:
            额外辅助信息
        """
        pass

    @abstractmethod
    def load_external_data(self):
        """
        为当前的执行任务加载外部数据

        Returns:
            应用层面的外部数据
        """
        pass
