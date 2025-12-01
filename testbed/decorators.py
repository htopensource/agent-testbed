import asyncio
import logging
import random
import threading
import time
from asyncio import Queue

import psutil
import torch
from datetime import datetime
from functools import partial, wraps
from typing import Optional, Dict, Any

from testbed.logger import getLogger

STATISTIC_LEVEL = 100
logging.addLevelName(STATISTIC_LEVEL, 'Statistic')

__executed_flag: Dict[str, bool] = dict()
__executed_data: Dict[str, Any] = dict()
__threads: Dict[str, tuple[threading.Thread,threading.Thread]] = dict()


def monitor_cpu_usage(random_id, interval: float=1.0):
    """监控CPU使用率。请勿在嵌套方法中使用"""
    max_cpu_usage = 0.0
    while __executed_flag.get(random_id, False):
        cpu_percent = psutil.cpu_percent(interval=1)  # 获取CPU使用率
        if max_cpu_usage < cpu_percent:
            max_cpu_usage = cpu_percent
        time.sleep(interval)  # 每隔指定时间检测一次

    __executed_data.setdefault(f'cpu_{random_id}', max_cpu_usage)
    # print(f'SET CPU - cpu_{random_id}, {max_cpu_usage}')
    return

def monitor_gpu_memory(random_id, interval: float=1.0):
    """监控GPU使用率。请勿在嵌套方法中使用"""
    # 记录初始GPU显存使用情况
    if torch.cuda.is_available():
        initial_gpu_memory = torch.cuda.memory_allocated()
    elif torch.xpu.is_available():
        initial_gpu_memory = torch.xpu.memory_allocated()
    else:
        __executed_data.setdefault(f'gpu_{random_id}', 0)
        # print(f'SET GPU - gpu_{random_id}, 0')
        return

    while __executed_flag.get(random_id, False):
        # 记录结束时的GPU显存使用情况
        if torch.cuda.is_available():
            final_gpu_memory = torch.cuda.memory_allocated()
            gpu_memory_used = final_gpu_memory - initial_gpu_memory
        elif torch.xpu.is_available():
            final_gpu_memory = torch.xpu.memory_allocated()
            gpu_memory_used = final_gpu_memory - initial_gpu_memory
        else:
            gpu_memory_used = 0

    __executed_data.setdefault(f'gpu_{random_id}', gpu_memory_used)
    # print(f'SET GPU - gpu_{random_id}, {gpu_memory_used}')
    return

def start_monitor(random_id, logger):
    # 创建一个新线程来运行CPU监控
    th_cpu = threading.Thread(target=monitor_cpu_usage, args=(random_id,))
    th_cpu.start()
    # 创建一个新线程来运行GPU监控
    th_gpu = threading.Thread(target=monitor_gpu_memory, args=(random_id,))
    th_gpu.start()
    __threads[random_id] = (th_cpu, th_gpu)
    return datetime.now()

def report_monitor(func_name, random_id, start_time, logger):
    end_time = datetime.now()
    elapsed_time = (end_time - start_time).total_seconds()
    __executed_flag.pop(random_id)
    th_cpu, th_gpu = __threads.pop(random_id)
    th_cpu.join()
    th_gpu.join()

    max_cpu_usage = __executed_data.pop(f'cpu_{random_id}')
    gpu_memory = __executed_data.pop(f'gpu_{random_id}')
    statistic = {
        "random": f"{random_id}",
        "func_name": f"{func_name}",
        "cpu_usage": f"{max_cpu_usage:.2f}%",
        "gpu_memory": f"{gpu_memory / 1024 ** 2:.2f}MB",
        "executed_in": f"{elapsed_time:.2f}",
        "time_unit": "second"
    }
    logger.log(STATISTIC_LEVEL, statistic)

def timeit(prefix: Optional[str]='Timer', logger: Optional[logging.Logger]=None):
    if logger is None:
        logger = getLogger(__name__, level=STATISTIC_LEVEL)

    def real_timeit_decorator(func):
        def wrapper(*args, **kwargs):
            start_time = datetime.now()
            result = func(*args, **kwargs)
            end_time = datetime.now()
            elapsed_time = (end_time - start_time).total_seconds()
            statistic = {
                "func_name": f"{func.__name__}",
                "executed_in": f"{elapsed_time}",
                "time_unit": "second"
            }
            logger.log(STATISTIC_LEVEL, f"[{prefix}] {statistic}")
            return result
        return wrapper
    return real_timeit_decorator

def monitor_generator_res(logger: Optional[logging.Logger]=None):
    if logger is None:
        logger = getLogger(__name__, level=STATISTIC_LEVEL)

    def real_monitor_generator_res_decorator(func):
        def wrapper(*args, **kwargs):
            random_id = 0
            while random_id == 0 or random_id in __executed_flag.keys():
                random_id = random.randint(2, 10000000)
            random_id = f'{random_id}'
            __executed_flag.setdefault(random_id, True)
            start_time = start_monitor(random_id, logger)
            yield from func(*args, **kwargs)
            logger.log(STATISTIC_LEVEL, 'THIS IS THE LAST CALL')
            report_monitor(func.__name__, random_id, start_time, logger)
            # return result
        return wrapper
    return real_monitor_generator_res_decorator

def monitor_res(logger: Optional[logging.Logger]=None):
    if logger is None:
        logger = getLogger(__name__, level=STATISTIC_LEVEL)

    def real_monitor_resources_decorator(func):
        def wrapper(*args, **kwargs):
            random_id = 0
            while random_id == 0 or random_id in __executed_flag.keys():
                random_id = random.randint(2, 10000000)
            random_id = f'{random_id}'
            __executed_flag.setdefault(random_id, True)
            start_time = start_monitor(random_id, logger)
            result = func(*args, **kwargs)
            report_monitor(func.__name__, random_id, start_time, logger)
            return result
        return wrapper
    return real_monitor_resources_decorator

