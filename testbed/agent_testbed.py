import subprocess
import time
import types
from concurrent.futures.thread import ThreadPoolExecutor

import psutil

from testbed.testbed import Testbed

_THREAD_MONITOR_FLAGS = {}

def monitor_cpu_usage(agent_name, interval: float=1.0):
    """监控CPU性能。请勿在嵌套方法中使用"""
    max_cpu_usage = 0.0
    min_available_memory = 0
    max_available_memory = 0
    curr_available_memory = 0
    _testbed = Testbed.get_testbed(agent_name)
    while agent_name in _THREAD_MONITOR_FLAGS and not _THREAD_MONITOR_FLAGS[agent_name]:
        curr_available_memory = psutil.virtual_memory().available
        if min_available_memory == 0 or curr_available_memory < min_available_memory:
            min_available_memory = curr_available_memory
        if max_available_memory == 0 or curr_available_memory > max_available_memory:
            max_available_memory = curr_available_memory

        _testbed.cpu_statistic.memory_used = max_available_memory - min_available_memory
        cpu_percent = psutil.cpu_percent(interval=1)  # 获取CPU使用率
        if max_cpu_usage < cpu_percent:
            max_cpu_usage = cpu_percent
        _testbed.cpu_statistic.cpu_percent = max_cpu_usage

        time.sleep(interval)  # 每隔指定时间检测一次


def monitor_gpu_usage(agent_name, interval: float=1.0):
    """监控GPU性能。请勿在嵌套方法中使用"""
    cmd = 'xpu-smi dump -m 0,5,18'
    _testbed = Testbed.get_testbed(agent_name)
    process = subprocess.Popen(cmd,
                               stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT,
                               shell=True, text=True)
    while agent_name in _THREAD_MONITOR_FLAGS and not _THREAD_MONITOR_FLAGS[agent_name]:
        output = process.stdout.readline()
        if output == '' and process.poll() is not None:
            break
        if output:
            _testbed.append_gpu_info(output)
        time.sleep(interval)  # 每隔指定时间检测一次
    try:
        process.kill()
    except:
        pass


def agent_testbed(func):
    def wrapper(self, *args, **kwargs):
        agent_name = self.name
        _testbed = Testbed.get_testbed(agent_name)
        with ThreadPoolExecutor() as executor:
            _THREAD_MONITOR_FLAGS.setdefault(agent_name, False)
            _cpu = executor.submit(monitor_cpu_usage, agent_name=agent_name)
            _gpu = executor.submit(monitor_gpu_usage, agent_name=agent_name)
            result = func(self, *args, **kwargs)
            if isinstance(result, types.GeneratorType):
                yield from result
                _THREAD_MONITOR_FLAGS[agent_name] = True
            else:
                _THREAD_MONITOR_FLAGS[agent_name] = True
                return result
    return wrapper
