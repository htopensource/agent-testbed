import importlib.util
import logging
import os
import sys
from os import PathLike
from typing import Optional, Any, TextIO

init_loggers = {}
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')


def getLogger(name: Optional[str],
              log_file: Optional[str|PathLike] = None,
              file_mode: Optional[str] = 'w+',
              level: Optional[int] = logging.DEBUG,
              stream:TextIO = None):
    logger_name = name or __name__.split('.')[0]
    logger = logging.getLogger(logger_name)
    logger.propagate = False
    if logger_name in init_loggers:
        add_file_handler_if_needed(logger, log_file, file_mode, level)
        return logger
    # logger.setLevel(level)
    # # 创建一个handler，用于将日志输出到控制台（屏幕）
    # ch = logging.StreamHandler(stream=stream or sys.stdout)
    # ch.setLevel(level)
    # # 定义handler的输出格式
    # formatter =  logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    # ch.setFormatter(formatter)
    # logger.addHandler(ch)

    # handle duplicate logs to the console
    # Starting in 1.8.0, PyTorch DDP attaches a StreamHandler <stderr> (NOTSET)
    # to the root logger. As logger.propagate is True by default, this root
    # level handler causes logging messages from rank>0 processes to
    # unexpectedly show up on the console, creating much unwanted clutter.
    # To fix this issue, we set the root logger's StreamHandler, if any, to log
    # at the ERROR level.
    for handler in logger.root.handlers:
        if type(handler) is logging.StreamHandler:
            handler.setLevel(logging.ERROR)

    stream_handler = logging.StreamHandler()
    handlers = [stream_handler]

    if importlib.util.find_spec('torch') is not None:
        is_worker0 = is_master()
    else:
        is_worker0 = True

    if is_worker0 and log_file is not None:
        file_handler = logging.FileHandler(log_file, file_mode)
        handlers.append(file_handler)

    for handler in handlers:
        handler.setFormatter(formatter)
        handler.setLevel(level)
        logger.addHandler(handler)

    if is_worker0:
        logger.setLevel(level)
    else:
        logger.setLevel(logging.ERROR)

    init_loggers[logger_name] = True
    return logger

def add_file_handler_if_needed(logger, log_file, file_mode, log_level):
    for handler in logger.handlers:
        if isinstance(handler, logging.FileHandler):
            return

    if importlib.util.find_spec('torch') is not None:
        is_worker0 = is_master()
    else:
        is_worker0 = True

    if is_worker0 and log_file is not None:
        file_handler = logging.FileHandler(log_file, file_mode)
        file_handler.setFormatter(formatter)
        file_handler.setLevel(log_level)
        logger.addHandler(file_handler)


def is_master():
    rank = int(os.getenv('RANK', -1))
    return rank in {-1, 0}