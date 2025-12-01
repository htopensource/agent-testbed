import importlib
import json
from typing import Optional, List, Union, Iterator, Dict

from qwen_agent import Agent
from qwen_agent.llm.schema import Message

AGENT_REGISTRY = {}

def register_agent(name, allow_overwrite=False):

    def decorator(cls):
        if not name in AGENT_REGISTRY:
            AGENT_REGISTRY[name] = cls

        return cls

    return decorator

def get_agent_metadata(template):
    return 'qwen_agent_ext.agents', template

def get_director(key, template, *args, **kwargs) -> Agent:
    if key in AGENT_REGISTRY:
        _clazz = AGENT_REGISTRY.get(key)
    else:
        module_name, class_name = get_agent_metadata(template)
        module = importlib.import_module(module_name)
        _clazz = getattr(module, class_name)
        AGENT_REGISTRY.setdefault(key, _clazz)

    _instance = _clazz(*args, **kwargs)
    return _instance


class AgentInfo:
    name: str
    description: str
    sys_prompt: str
    director_cfg: dict
    template: str
    rag_files: str
    add_kwargs: str
    tools_json: str

    @property
    def kwargs(self) -> dict:
        return json.loads(self.add_kwargs)

    @property
    def files(self) -> List[str]:
        return self.rag_files.split(',')

    @property
    def llm_cfg(self) -> dict:
        return json.loads(self.director_cfg)

    @property
    def tools(self) -> dict:
        return json.loads(self.tools_json)


class AIAgent:
    def __init__(self, agent_info: Optional[AgentInfo] = None):
        assert agent_info is not None, f'Please provide the agent information record.'
        self.unique = agent_info.name
        self.unique += agent_info.director_cfg.get('api_base', '')
        self.unique += agent_info.director_cfg.get('model', '')

        # Assistant(function_list,llm,system_message,name,description,files,**kwargs)
        args = (agent_info.tools, agent_info.director_cfg,
                agent_info.sys_prompt, agent_info.name,
                agent_info.description, agent_info.files)
        self.agent = get_director(agent_info.template, args=args, **agent_info.kwargs)

    def run(self, messages: list[dict | Message], **kwargs) -> Union[Iterator[List[Message]], Iterator[List[Dict]]]:
        return self.agent.run(messages, **kwargs)