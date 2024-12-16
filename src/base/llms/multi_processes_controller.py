import multiprocessing
from tqdm import tqdm


class MultiProcessesController:
    """多线程批量运行控制
    """

    def __init__(self) -> None:
        self.tasks = []
        self.results = {}

    def save_results(self, func, _index):
        def wrapper():
            result = func()
            self.results[_index] = result
            return result

        return wrapper

    def append(self, func, *args):
        """
        添加待并行执行的函数

        Args:
            func: 指定的函数
            *args: 当前函数的参数

        Returns:

        """
        self.tasks.append({'func': func, 'args': args})

    def clear(self):
        """清空当前的任务和执行结果
        """
        self.tasks = []
        self.results = {}

    def run(self, batch_size):
        """执行获取结果

        Args:
            batch_size (_type_): 窗口值
        """
        results = []
        for i in tqdm(range(0, len(self.tasks), batch_size)):
            with multiprocessing.Pool() as p:
                if len(self.tasks[0]['args']) > 0:
                    tmp_results = p.map(self.tasks[0]['func'], [t['args'] for t in self.tasks[i:i + batch_size]] )
                else:
                    tasks = [p.apply_async(t['func']) for t in self.tasks[i:i + batch_size]]
                    # 确保所有进程完成
                    tmp_results = [t.get() for t in tasks]
                results.extend(tmp_results)
        return results

