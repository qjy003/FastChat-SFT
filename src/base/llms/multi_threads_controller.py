import threading
from tqdm import tqdm


class MultiThreadsController:
    """多线程批量运行控制
    """

    def __init__(self) -> None:
        self.tasks = []
        self.results = {}

    def save_results(self, func, _index):
        def wrapper(*value, **kwargs):
            result = func(*value, **kwargs)
            self.results[_index] = result
            return result

        return wrapper

    def append(self, func, *args):
        """添加待并行的方法和方法的入参

        Args:
            func (_type_): 重复执行的函数
            args: 函数的入参
        """
        self.tasks.append(threading.Thread(target=self.save_results(func, len(self.tasks)), args=args))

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
        self.results = {}
        for i in range(0, len(self.tasks), batch_size):
            for thread in self.tasks[i:i + batch_size]:
                thread.start()
            for thread in self.tasks[i:i + batch_size]:
                thread.join()
        results = [self.results.get(i) for i in range(len(self.tasks))]
        return results
