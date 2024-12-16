from abc import ABC, abstractmethod, ABCMeta
from src.base.trigger import TriggerModule


class MultiInfoTriggerModule(TriggerModule, ABC):
    """
    一次性回复多条信息时的场景触发器
    """

    def set_info_modules(self, info_modules: list) -> None:
        """
         配置当前多信息回复模块内的信息模型

        Args:
            info_modules: 当前可用于一次性多回复的信息模块

        Returns:
            无
        """
        setattr(self, 'info_modules', {getattr(info_module, 'info_name'): info_module for info_module in info_modules})
