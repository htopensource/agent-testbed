import re
import time
import math
from typing import Union, List, Any

from pydantic import BaseModel
from qwen_agent.llm.schema import Message
import tiktoken

tiktoken_encoding = tiktoken.get_encoding('gpt2')
float_pattern = re.compile(r'^\d+(\.\d+)?$')

class TestbedItem(BaseModel):
    index: int = 0
    key: str = None
    duration: float = 0.0

    def __init__(self, /, **data: Any) -> None:
        super().__init__(**data)
        self._start = time.perf_counter()

    def __str__(self):
        return (f'{self.key}:\n\tFunction Duration: {self.duration}'
                f'\n\n')

    def finished(self):
        self.duration = time.perf_counter() - self._start

    def to_str(self):
        return (f'Action {self.index}: {self.key}, Duration (s): {"{:.2f}".format(self.duration if self.duration > 0 else (time.perf_counter() - self._start))}:'
                f'\n')

class TestbedOAIItem(TestbedItem):
    first_duration: float = 0.0
    first_tokens: int = 0
    output_tokens: int = 0
    input_tokens: int = 0

    def first_response(self, content: str):
        self.first_duration = time.perf_counter() - self._start
        self.first_tokens = len(tiktoken_encoding.encode(content))

    def full_response(self, content: str):
        self.duration = time.perf_counter() - self._start
        self.output_tokens = len(tiktoken_encoding.encode(content))

    def set_completion_tokens(self, output_tokens: int):
        self.duration = time.perf_counter() - self._start
        self.output_tokens = output_tokens

    def set_request(self, messages: Union[str | list | dict]):
        content = ''
        if messages and isinstance(messages, List):
            for msg in messages:
                if isinstance(msg, Message):
                    content += '\n' + msg.content
                elif isinstance(msg, dict):
                    content += '\n' + msg['content']
                else:
                    content += '\n' + msg
        elif messages and isinstance(messages, dict):
            for msg in messages:
                content += '\n' + msg['content']
        else:
            content = messages

        if content:
            self.input_tokens = len(tiktoken_encoding.encode(content))

    @property
    def total_tokens(self):
        return self.input_tokens + self.output_tokens

    @property
    def output_throughput(self):
        duration = self.duration if self.duration > 0 else (time.perf_counter() - self._start)
        return math.ceil(self.output_tokens / duration * 100) / 100

    @property
    def total_throughput(self):
        duration = self.duration if self.duration > 0 else (time.perf_counter() - self._start)
        return math.ceil(self.total_tokens / duration * 100) / 100


    # def __str__(self):
    #     return ('{}:\n\tOAI Duration (s): {:.2f}'
    #             '\n\tInput Tokens: {}'
    #             '\n\tOutput Tokens: {}'
    #             '\n\tTotal Tokens: {}'
    #             '\n\tOutput Token Throughput (tok/s): {}'
    #             '\n\tTotal Token Throughput (tok/s): {}'
    #             '\n\tFist Tokens: {}'
    #             '\n\tFirst Response Duration: {:.2f}'
    #             '\n\n').format(self.key, self.duration, self.input_tokens, self.output_tokens,
    #                            self.total_tokens, self.output_throughput, self.total_throughput,
    #                            self.first_tokens, self.first_duration)

    def to_str(self):
        return (f'Action {self.index}: {self.key}, Duration (s): {"{:.2f}".format(self.duration if self.duration > 0 else (time.perf_counter() - self._start))}:'
                f'\n\tInput Tokens: {self.input_tokens}'
                f', Output Tokens: {self.output_tokens}'
                f', Total Tokens: {self.total_tokens}'
                f'\n\tFist Tokens: {self.first_tokens}'
                f', First Response Duration: {"{:.2f}".format(self.first_duration)}'
                f'\n\tOutput Token Throughput (tok/s): {self.output_throughput}'
                f', Total Token Throughput (tok/s): {self.total_throughput}\n')

class GpuStatistic(BaseModel):
    device: int = 0
    gpu_utilization: float = 0.0
    gpu_memory_utilization: float = 0.0
    gpu_memory_used: float = 0.0

class CpuStatistic(BaseModel):
    cpu_percent: float = 0.0
    memory_used: int = 0

testbed_holder = {}
class Testbed(BaseModel):
    items: List[TestbedOAIItem] = []
    cpu_statistic: CpuStatistic = CpuStatistic()
    # duration: float = 0.0
    gpu_statistics: dict[str, GpuStatistic] = {}

    @staticmethod
    def get_testbed(agent_name, create=True) -> 'Testbed':
        if agent_name and create and agent_name not in testbed_holder:
            # testbed = Testbed()
            testbed_holder.setdefault(agent_name, Testbed())
        return testbed_holder.get(agent_name)

    @staticmethod
    def remove(agent_name):
        if agent_name and agent_name in testbed_holder:
            testbed_holder.pop(agent_name)

    @staticmethod
    def new_oai_item(agent_name, item_key) -> TestbedOAIItem:
        testbed = Testbed.get_testbed(agent_name)
        item = TestbedOAIItem()
        item.index = len(testbed.items) + 1
        item.key = item_key
        Testbed.get_testbed(agent_name).append(item)
        return item

    @staticmethod
    def new_item(agent_name, item_key) -> TestbedItem:
        testbed = Testbed.get_testbed(agent_name)
        item = TestbedItem(key=item_key)
        item.index = len(testbed.items) + 1
        Testbed.get_testbed(agent_name).append(item)
        return item

    def append(self, item: TestbedItem):
        self.items.append(item)

    # def get_duration(self):
    #     return time.perf_counter() - self.duration

    def append_gpu_info(self, gpu_info: str):
        for line in gpu_info.split('\n'):
            dumps = [x.strip() for x in line.split(',')]
            if len(dumps) < 2 or not dumps[1].isdigit():
                continue
            device = dumps[1]
            if not device in self.gpu_statistics:
                self.gpu_statistics.setdefault(device, GpuStatistic(device=device))
            item = self.gpu_statistics.get(device)
            if float_pattern.match(dumps[2]) and item.gpu_utilization < float(dumps[2]):
                item.gpu_utilization = float(dumps[2])
            if float_pattern.match(dumps[3]) and item.gpu_memory_utilization < float(dumps[3]):
                item.gpu_memory_utilization = float(dumps[3])
            if float_pattern.match(dumps[4]) and item.gpu_memory_used < float(dumps[4]):
                item.gpu_memory_used = float(dumps[4])



    def __str__(self):
        # output=['CPU Percent: {}%, Memory Used: {}, Duration(s): {}'.format(self.cpu_percent, self.memory_used, self.duration)]
        output = []
        for item in self.items:
            output.append(item.to_str())
        return '\n'.join(output)

    def to_str(self):
        output = [] # output=['CPU Percent: {}%, Memory Used: {}, Duration(s): {}'.format(self.cpu_percent, self.memory_used, self.duration)]
        input_tokens = 0
        output_tokens = 0
        for item in self.items:
            if input_tokens == 0 and hasattr(item, 'input_tokens') and item.input_tokens > 0:
                input_tokens = item.input_tokens

            if hasattr(item, 'output_tokens') and item.output_tokens > 0:
                output_tokens += item.output_tokens

            output.append(item.to_str())
        output.append(f'=== CPU Percent: {self.cpu_percent}%, Memory Used: {self.memory_used}, Duration(s): {self.duration}, Total Output Tokens: {output_tokens} ===')
        return '\n'.join(output)