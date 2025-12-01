from abc import ABC, abstractmethod

from qwen_agent.utils.utils import merge_generate_cfgs
from utils import merge_tools


class AgentDescriber(ABC):
    name: str = None
    display_name: str = None
    llm_cfg: dict = {
        'model_type': 'oai_ext',
        'model': 'qwq-32b',
        'model_server': 'http://127.0.0.1:18001/v1',
        # 'model': 'deepseek-reasoner',
        # 'model_server': 'https://api.deepseek.com/v1',
        # 'api_key': '[your key]',
        'api_key': 'EMPTY',
        'generate_cfg': {
            'fncall_prompt_type': 'qwen',
            'max_retries': 2
        },
    }
    description: str = None
    tools: list = []
    agent_class: type = None


def init_agent_bot(agent_describer:AgentDescriber, ext_llm_cfg, ext_tools):
    system = (agent_describer.description or
              ('你是一个文件处理助手。请认真理解用户需求，执行文件处理操作。'
               # '# 然后必须调用`final_result`工具来做文件最终处理'
               ))
    merged_llm_cfg = merge_generate_cfgs(agent_describer.llm_cfg, ext_llm_cfg)
    merged_llm_cfg['generate_cfg']['agent_name'] = agent_describer.name
    merged_tools = merge_tools(agent_describer.tools, ext_tools=ext_tools)
    return agent_describer.agent_class(
        llm=merged_llm_cfg,
        name=agent_describer.name,
        description=agent_describer.description,
        system_message=system,
        function_list=merged_tools,
    )
