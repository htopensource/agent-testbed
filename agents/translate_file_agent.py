from qwen_agent_ext.agents.fncall_agent_ext import FnCallAgentExt
from qwen_agent_ext.base_ext import AgentDescriber
from agents.base import register_agent


@register_agent('翻译助手')
class TranslateFileAgent(AgentDescriber):
    name: str = '翻译助手'
    display_name = '翻译助手'
    description: str = '你是文档翻译助手，可以使用工具进行文件翻译工作。若翻译完成，则不要重复执行操作。'
    tools = [{
        'name': 'file_translator',
        'batch_size': 1000,
        'translator_cfg': {
            'name': 'llm_translator',
            'model': 'qwq-32b',
            'model_server': 'http://127.0.0.1:18001/v1',
            'api_key': 'EMPTY'
        }
    }]
    agent_class = FnCallAgentExt
