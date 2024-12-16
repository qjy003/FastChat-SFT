import copy
import time
import asyncio

import nest_asyncio
from tqdm import tqdm
from src.base.llms.send import RequestModule
from src.base.llms.utils import convert_asyncs_2_normals


class AsyncRequest():
    """
    异步大模型请求管理器
    """

    def __init__(self):
        self.tasks = []
        nest_asyncio.apply()

    def append(self, async_task):
        """
        向并行执行的列表当中执行添加一个大模型请求模型
        """
        self.tasks.append(async_task)

    def extend(self, async_tasks):
        """向任务列表当中拼接一个子列表

        Args:
            async_tasks (_type_): 待拼接的子任务列表

        Returns:
            _type_: 无
        """
        self.tasks.extend(async_tasks)

    def clear(self):
        self.tasks = []

    @convert_asyncs_2_normals
    def async_request(self, tasks):
        return tasks

    # @convert_async_2_normal
    def run(self, batch_size: int = 5):
        """
        按照指定的batch_size大小来逐个batch执行异步请求
        """
        results = []
        start_time = time.time()
        for i in tqdm(range(0, len(self.tasks), batch_size)):
            # tmp_results = await asyncio.gather(*self.tasks[i:i+batch_size])
            tmp_results = self.async_request(self.tasks[i:i + batch_size])
            results.extend(copy.deepcopy(tmp_results))
        end_time = time.time()
        print(f"cost time:{end_time - start_time}s")
        return results
