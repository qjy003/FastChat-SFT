import json
import random
import numpy as np
from src.base.app import SFTApplication
from src.utils import load_json_file, get_last_different_stage, weight_choice, generate_china_mobile_number
from typing import Any
# 导入触发器
from src.triggers.chat import Chat
from src.triggers.busy import Busy
from src.triggers.doubt import Doubt
from src.triggers.question import Question
from src.triggers.unwilling import UnWilling
from src.triggers.multi_info import MultiInfo
from src.triggers.initialize import Initialize
from src.triggers.infos.address import Address

from src.triggers.give_fixed_info import GiveFixedInfo
from src.triggers.infos.company_name import CompanyName
from src.triggers.infos.contact_name import ContactName
from src.triggers.push_sale_contact import PushSaleContact
from src.triggers.sale_related_question import SaleQuestion
from src.triggers.infos.contact_mobile import ContactMobile
from src.triggers.positive_response import PositiveResponse
from src.triggers.specify_wrong_info import SpecifyWrongInfo
from src.triggers.specify_no_fix_info import SpecifyNoFixInfo
from src.triggers.specify_has_fix_info import SpecifyHasFixInfo
from src.triggers.specify_correct_info import SpecifyCorrectInfo
from src.triggers.unwill_answer_address import UnWillAnswerAddress
from src.triggers.specify_has_wrong_info import SpecifyHasWrongInfo
from src.triggers.infos.logistic_service import LogisticService
from src.triggers.specify_logistic_service import SpecifyLogisticSerVice
from src.triggers.specify_no_logistic_service import SpecifyNoLogisticSerVice
# 导入思考模块
from src.thinks.info_confirm import InfoConfirm
from src.thinks.collect_info import CollectInfo
from src.thinks.check_is_agree import CheckIsAgree
from src.thinks.collect_address import CollectAddress
from src.thinks.tmp_collect_info import TmpCollectInfo
from src.thinks.fix_info_confirm import FixInfoConfirm
from src.thinks.check_is_question import CheckIsQuestion
from src.thinks.recognize_willing import RecognizeWilling
from src.thinks.answer_address_willing import AnswerAddressWilling
from src.thinks.recognize_unwilling import CooperationUnWillingRecognize
from src.thinks.cooperation_intention_recognize import CooperationIntentionRecognize
from src.thinks.ensure_logisitic_service import EnsureLogisiticService
# 导入回复模块
from src.replys.fix_info import FixInfo
from src.replys.greeting import Greeting
from src.replys.ask_address import AskAddress
from src.replys.conclude_info import ConcludeInfo
from src.replys.ask_company_name import AskCompanyName
from src.replys.ask_contact_info import AskContactInfo
from src.replys.end_conversation_1112 import EndConversation
from src.replys.fixed_info_confirm import FixedInfoConfirm
from src.replys.busy_end_conversation import BusyEndConversation
from src.replys.unwilling_end_conversation import UnWillingEndConversation
from src.replys.logistic_service import EnsureLogisticServiceConversation
# 导入知识库模块
from src.querys.qiwei_database import QiweiDataBase


class QiweiSimplified(SFTApplication):
    """
    企微简版算法微调数据产出核心控制器
    """

    def initialize(self) -> None:
        """
        初始化添加当前企微算法相关的模块
        Returns:
            无
        """
        # 触发器模块
        self.add_trigger_module(Question(), module_name="question")
        self.add_trigger_module(Chat(), module_name="chat")
        self.add_trigger_module(Busy(), module_name="busy")
        self.add_trigger_module(UnWilling(), module_name="unwilling", black_list=['end_conversation'])
        self.add_trigger_module(Initialize(),
                                module_name="initialize",
                                white_list=[])
        self.add_trigger_module(SpecifyWrongInfo(),
                                module_name="specify_wrong_info",
                                white_list=['conclude_info', 'fixed_info_confirm'])
        self.add_trigger_module(SpecifyCorrectInfo(),
                                module_name="specify_correct_info",
                                white_list=["conclude_info"])
        self.add_trigger_module(GiveFixedInfo(),
                                module_name="give_fixed_info",
                                white_list=["conclude_info", "fix_info", "fixed_info_confirm"])
        self.add_trigger_module(SpecifyNoFixInfo(),
                                module_name="specify_no_fix_info",
                                white_list=["fixed_info_confirm"])
        self.add_trigger_module(SpecifyHasFixInfo(),
                                module_name="specify_has_fix_info",
                                white_list=["fixed_info_confirm"])
        self.add_trigger_module(SpecifyHasWrongInfo(),
                                module_name="specify_has_wrong_info",
                                white_list=["conclude_info", "fixed_info_confirm"])
        self.add_trigger_module(UnWillAnswerAddress(),
                                module_name="unwill_answer_address",
                                white_list=['ask_address'])
        self.add_trigger_module(Doubt(), module_name="doubt")
        multi_info_module = MultiInfo()
        multi_info_module.set_info_modules([CompanyName(), Address(), ContactName(), ContactMobile()])
        self.add_trigger_module(multi_info_module,
                                module_name="multi_info",
                                white_list=['ask_company_name', 'ask_contact_info', 'ask_address'])
        self.add_trigger_module(CompanyName(),
                                module_name='company_name',
                                white_list=['ask_company_name', 'ask_contact_info', 'ask_address'])
        self.add_trigger_module(Address(),
                                module_name='address',
                                white_list=['ask_company_name', 'ask_contact_info', 'ask_address'])
        self.add_trigger_module(ContactName(),
                                module_name='contact_name',
                                white_list=['ask_company_name', 'ask_contact_info', 'ask_address'])
        self.add_trigger_module(ContactMobile(),
                                module_name='contact_mobile',
                                white_list=['ask_company_name', 'ask_contact_info', 'ask_address'])
        self.add_trigger_module(LogisticService(),
                                module_name='logistic_service',
                                white_list=['ask_company_name', 'ask_contact_info', 'ask_address', 'end_conversation',
                                            "conclude_info", "fix_info", "fixed_info_confirm"])
        self.add_trigger_module(SpecifyLogisticSerVice(),
                                module_name='specify_logistic_service',
                                white_list=["ensure_logistic_service_conversation"])
        self.add_trigger_module(SpecifyNoLogisticSerVice(),
                                module_name='specify_no_logistic_service',
                                white_list=["ensure_logistic_service_conversation"])
        self.add_trigger_module(PositiveResponse(),
                                module_name="positive_response",
                                white_list=['ask_company_name', 'ask_contact_info', 'ask_address', 'end_conversation'])
        self.add_trigger_module(PushSaleContact(), module_name="push_sale_contact", black_list=["ensure_logistic_service_conversation"])
        self.add_trigger_module(SaleQuestion(),
                                module_name="sale_question",
                                black_list=["ensure_logistic_service_conversation"])
        # 配置思考模块
        self.add_think_module(FixInfoConfirm(is_product_data=False),
                              module_name="fix_info_confirm",
                              white_list=["fixed_info_confirm"])
        self.add_think_module(AnswerAddressWilling(is_product_data=False),
                              module_name="answer_address_willing",
                              white_list=['ask_address'])
        self.add_think_module(CooperationIntentionRecognize(is_product_data=False),
                              module_name="cooperation_intention_recognize")
        # self.add_think_module(CooperationUnWillingRecognize(),
        #                       module_name="recognize_unwilling")
        # self.add_think_module(RecognizeWilling(),
        #                       module_name="recognize_willing")
        self.add_think_module(CollectInfo(),
                              module_name="collect_info")
        self.add_think_module(TmpCollectInfo(is_product_data=False),
                              module_name="tmp_collect_info")
        # self.add_think_module(CollectAddress(),
        #                       module_name="collect_address")
        self.add_think_module(InfoConfirm(is_product_data=False),
                              module_name="info_confirm",
                              white_list=['conclude_info'])
        self.add_think_module(CheckIsQuestion(is_product_data=False),
                              module_name="check_is_question")
        self.add_think_module(CheckIsAgree(is_product_data=True),
                              module_name="check_is_agree",
                              white_list=['end_conversation'])
        self.add_think_module(EnsureLogisiticService(is_product_data=True),
                              module_name="ensure_logistic_service",
                              white_list=['ensure_logistic_service_conversation'])
        # 配置回复模块
        self.add_reply_module(Greeting(is_product_data=False), module_name='greeting')
        self.add_reply_module(AskCompanyName(is_product_data=False), module_name="ask_company_name")
        self.add_reply_module(AskContactInfo(is_product_data=False), module_name="ask_contact_info")
        self.add_reply_module(AskAddress(is_product_data=False), module_name="ask_address")
        self.add_reply_module(ConcludeInfo(is_product_data=False), module_name="conclude_info")
        self.add_reply_module(FixInfo(is_product_data=False), module_name="fix_info")
        self.add_reply_module(FixedInfoConfirm(is_product_data=False), module_name="fixed_info_confirm")
        self.add_reply_module(EndConversation(is_product_data=False), module_name="end_conversation")
        self.add_reply_module(BusyEndConversation(is_product_data=False), module_name="busy_end_conversation")
        self.add_reply_module(UnWillingEndConversation(is_product_data=False), module_name="unwilling_end_conversation")
        self.add_reply_module(EnsureLogisticServiceConversation(is_product_data=True), module_name='ensure_logistic_service_conversation')
        # 知识查询模块
        # self.add_query_module(QiweiDataBase(), module_name="qiwei_database")

    def update_chat_stage(self,
                          original_chat_stage: str,
                          trigger: str,
                          original_customer_info: dict,
                          updated_customer_info: dict,
                          messages: list,
                          initialized_customer_info: dict,
                          salesperson_name: str,
                          external_info: dict) -> str:
        original_chat_stage = original_chat_stage if original_chat_stage \
                                                     not in ['busy_end_conversation', 'unwilling_end_conversation'] \
            else get_last_different_stage(original_chat_stage, messages)
        if trigger == 'logistic_service' and updated_customer_info.get("特殊物流需求", "") != "":
            return 'ensure_logistic_service_conversation'
        if trigger == 'initialize':
            return 'greeting'
        if trigger == 'busy':
            return 'busy_end_conversation'
        elif trigger == 'unwilling':
            return 'unwilling_end_conversation'
        elif (updated_customer_info.get("公司名称", "") == "" or \
              not updated_customer_info.get("公司名称")['is_valid']) \
                and original_chat_stage in ['ask_company_name', 'ask_address', 'ask_contact_info']:
            return 'ask_company_name'
        elif updated_customer_info.get("联系方式", "") == "" or \
                not updated_customer_info.get("联系方式")['is_valid'] and \
                original_chat_stage in ['ask_company_name', 'ask_address', 'ask_contact_info']:
            return 'ask_contact_info'
        elif (updated_customer_info.get("发货地地址", "") == "" or \
              not updated_customer_info.get("发货地地址")['is_valid']) and \
                trigger != 'unwill_answer_address' and \
                original_chat_stage in ['ask_company_name', 'ask_address', 'ask_contact_info']:
            return 'ask_address'
        elif original_chat_stage in ['ask_company_name', 'ask_contact_info', 'ask_address'] and \
                (updated_customer_info.get("公司名称", "") != "" and
                 updated_customer_info.get("公司名称")['is_valid']) and \
                (updated_customer_info.get("联系方式", "") != "" and
                 updated_customer_info.get("联系方式")['is_valid']) and \
                ((updated_customer_info.get("发货地地址", "") != "" and
                  updated_customer_info.get("发货地地址")['is_valid']) or
                 trigger == 'unwill_answer_address') and \
                trigger not in ['specify_has_fix_info', 'specify_has_wrong_info', 'specify_wrong_info']:
            return 'conclude_info'
        elif original_chat_stage == 'conclude_info' and \
                trigger in ['specify_has_wrong_info', 'specify_wrong_info']:
            return 'fix_info'
        elif original_chat_stage == 'fix_info' and \
                ((updated_customer_info.get("公司名称", "") != "" and
                  not updated_customer_info.get("公司名称")['is_valid']) or
                 (updated_customer_info.get("联系方式", "") != "" and
                  not updated_customer_info.get("联系方式")['is_valid']) or
                 ((updated_customer_info.get("发货地地址", "") != "" and
                   not updated_customer_info.get("发货地地址")['is_valid']))):
            return 'fix_info'
        elif original_chat_stage in ['conclude_info', 'fix_info'] and \
                trigger in ['give_fixed_info']:
            return 'fixed_info_confirm'
        elif original_chat_stage == 'conclude_info' and \
                trigger == 'specify_correct_info':
            return 'end_conversation'
        elif original_chat_stage == 'fixed_info_confirm' and \
                trigger == 'specify_no_fix_info':
            return 'end_conversation'
        elif original_chat_stage == 'fixed_info_confirm' and \
                trigger in ['specify_has_wrong_info', 'specify_wrong_info', 'specify_has_fix_info']:
            return 'fix_info'
        elif original_chat_stage == 'fixed_info_confirm' and \
                trigger == 'give_fixed_info':
            return 'fixed_info_confirm'
        elif trigger in ['specify_no_logistic_service', 'specify_logistic_service'] and \
                original_chat_stage == "ensure_logistic_service_conversation":
            for item in messages:
                if item['trigger'] not in ['specify_logistic_service', 'specify_no_logistic_service']:
                    chat_stage = item['original_chat_stage']
            return chat_stage
        else:
            return original_chat_stage

    def select_trigger(self,
                       original_chat_stage: str,
                       messages: list,
                       original_customer_info: dict,
                       initialized_customer_info: dict,
                       salesperson_name: str,
                       external_info: dict,
                       recommended_trigger: str) -> str:
        if len(messages) <= 0:
            return 'initialize'
        else:
            # map_info_name_2_trigger = {
            #     "公司名称": "company_name",
            #     "联系人": "contact_name",
            #     "联系方式": "contact_mobile",
            #     "发货地地址": "address"
            # }
            # trigger_freqs = {}
            # chat_stage_freqs = {}
            # for message in messages:
            #     trigger_freqs[message['trigger']] = 1 if message['trigger'] not in \
            #                             trigger_freqs else trigger_freqs[message['trigger']] + 1
            #     chat_stage_freqs[message['original_chat_stage']] = 1 if message['original_chat_stage'] not in \
            #                             chat_stage_freqs else chat_stage_freqs[message['original_chat_stage']] + 1
            # invalid_info_items = [map_info_name_2_trigger[k] for k, v in original_customer_info.items() if
            #                       v != "" and not v["is_valid"]]
            # lack_info_items = [map_info_name_2_trigger[k] for k, v in original_customer_info.items() if v == ""]
            # candidates = {c: 1 for c in self.reply_trigger_modules[original_chat_stage] if
            #               trigger_freqs.get(c, 0) < 3}
            # if original_chat_stage in ['ask_company_name', 'ask_contact_info', 'ask_address'] and messages[-1][
            #         'trigger'] != 'initialize':
            #     # 针对客服首次询问问题进行回应
            #     if chat_stage_freqs.get(original_chat_stage, 0) > 3:
            #         # 有错误优先回应错误
            #         if len(invalid_info_items) > 0:
            #             for k, v in map_info_name_2_trigger.items():
            #                 if v in invalid_info_items:
            #                     return v
            #         # 有空缺则回复空缺
            #         if len(lack_info_items) > 0:
            #             lack_info_items.append('multi_info')
            #             return random.choice(lack_info_items)
            #     else:
            #         return recommended_trigger
            # elif len(candidates) > 0:
            #     return random.choice(list(candidates.keys()))
            # else:
            return recommended_trigger

    def is_end_chat(self,
                    original_chat_stage: str,
                    original_customer_info: dict,
                    messages: list,
                    initialized_customer_info: dict,
                    salesperson_name: str,
                    is_urgent: bool,
                    trajectory: dict,
                    external_info: dict) -> bool:
        if is_urgent:
            try:
                if trajectory is None or \
                        len([m for m in messages if m.get('role') == 'salesperson']) < len(trajectory.get('trajectory')):
                    return False
                else:
                    return True
            except:
                raise ValueError('异常!')
        trigger_freqs = {}
        chat_stage_freqs = {}
        for message in messages:
            trigger_freqs[message['trigger']] = 1 if message['trigger'] not in trigger_freqs else trigger_freqs[message[
                'trigger']] + 1
            chat_stage_freqs[message['original_chat_stage']] = 1 if message['original_chat_stage'] not in trigger_freqs \
                else chat_stage_freqs[message['original_chat_stage']] + 1
        if any([chat_stage_freqs.get(s, 0) > 10 for s in
                ['end_conversation', 'busy_end_conversation', 'unwilling_end_conversation']]):
            return True
        elif any([chat_stage_freqs.get(s, 0) > 0 for s in
                  ['end_conversation', 'busy_end_conversation', 'unwilling_end_conversation']]):
            return True if random.random() < 0.3 else False
        else:
            return False

    def set_initialized_chat_stage(self) -> str:
        return 'greeting'

    def load_salesperson_names(self) -> list:
        return list(load_json_file("data/aug_data/external/销售人员名字.json"))

    def gen_llm_train_data(self, prompt: str, prompt_result: str) -> Any:
        return {
            "instruction": "",
            "input": json.dumps(prompt, ensure_ascii=False),
            "output": json.dumps(prompt_result, ensure_ascii=False),
            "history": []
        }

    def gen_initialized_customer(self, trigger_modules: dict, recommended_customer_info: dict) -> dict:
        # multi_info_module = trigger_modules.get('multi_info')
        # customer_info = {k: v.get_data(is_valid=True) if random.random() > 0.5 else "" for k, v in
        #                  getattr(multi_info_module, 'info_modules').items()}
        # return customer_info
        return recommended_customer_info

    def gen_external_info(self,
                          initialized_customer_info: dict,
                          external_data: dict,
                          is_urgent: bool,
                          urgent_module_info: dict) -> dict:
        """
        构建额外的客户信息数据


        Args:
            initialized_customer_info: 初始状态下的客户信息
            external_data: 系统级外部数据
            is_urgent: 是否处于紧急输出数据的状态
            urgent_module_info: 目前期望紧急输出的模块的信息

        Returns:
            生成外部数据
        """
        customer_type = random.choice(['权益投放', '常规分组1', '常规分组2', '常规分组3', '常规分组4', '对照组'])
        is_duplicate = random.choice([True, False])
        sale_name = random.choice(external_data.get('sale_names', []))
        sale_mobile = generate_china_mobile_number()
        link = random.choice(external_data.get('links', []))
        if is_urgent and urgent_module_info['module_name'] in ['end_conversation', 'greeting']:
            customer_type = '权益投放' if '权益投放' in urgent_module_info['module_label'] else (
                urgent_module_info['module_label'] if urgent_module_info['module_label'] in ['常规分组1', '常规分组2', '常规分组3',
                                                                                             '常规分组4'] else customer_type)
            is_duplicate = True if '重复' in urgent_module_info['module_label'] else False
        return {'customer_type': customer_type,
                'is_duplicate': is_duplicate,
                'sale_name': sale_name,
                'sale_mobile': sale_mobile,
                'link': link}

    def load_external_data(self):
        """
        为当前的执行应用导入外部数据
        Returns:
            外部数据
        """
        return {
            'sale_names': load_json_file("data/aug_data/external/CRM销售名字.json"),
            'links': load_json_file("data/aug_data/external/自助签约链接.json")
        }
