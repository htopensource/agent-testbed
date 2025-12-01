from abc import ABC, abstractmethod
from typing import Optional, List, Union

EXAMPLE_REGISTRY = {
}

def register_example(name, allow_overwrite=False):

    def decorator(cls):
        if cls.name and (cls.name != name):
            raise ValueError(f'{cls.__name__}.name="{cls.name}" conflicts with @register_example(name="{name}").')
        cls.name = name
        if not name in EXAMPLE_REGISTRY:
            EXAMPLE_REGISTRY[name] = cls

        return cls

    return decorator

def get_example(name, *args, **kwargs):
    clazz = EXAMPLE_REGISTRY[name]
    instance = clazz(*args, **kwargs)
    return instance
    # return EXAMPLE_REGISTRY[name](*args, **kwargs)

def merge_tools(ori_tools, ext_tools):
    _name = 'name'
    for tool in ext_tools:
        if isinstance(tool, str) and tool not in ori_tools:
            ori_tools.append(tool)
        elif isinstance(tool, dict) and _name in tool:
            item = next((x for x in ori_tools if isinstance(x, dict) and x[_name] == tool[_name]), {})
            if 'name' in item:
                new_item = {**item, **tool}
                ori_tools.remove(item)
            else:
                new_item = tool
            ori_tools.append(new_item)

class GradioUIExample(ABC):
    name: str = ''
    # llm_cfg: dict = None
    # tools: Union[List[dict], List[str]] = []

    def __init__(self, llm_cfg):
        self.llm_cfg = llm_cfg

    @abstractmethod
    def run(self,
            sys_prompt: Optional[str]=None,
            server_name: Optional[str]=None,
            server_prot: Optional[int]=None,
            share: Optional[bool]=None,
            **kwargs):
        raise NotImplementedError

    @abstractmethod
    def init_agent_service(self, sys_prompt: Optional[str] = None):
        raise NotImplementedError
