from qwen_agent.agents import FnCallAgent

from agents.base import register_agent
from qwen_agent_ext.agents.fncall_agent_ext import FnCallAgentExt
from qwen_agent_ext.base_ext import AgentDescriber, init_agent_bot


@register_agent('PDF图片助手')
class ExtractPdfImages(AgentDescriber):

    name: str = 'PDF图片助手'
    display_name = 'PDF图片助手'
    description: str = ('你是一个聪明的PDF助手，能够导出PDF中的图片，还可以解析图片中的内容。'
                        '你需要根据你可使用的工具能力，将用户指令拆分成适当的步骤执行，直至最终完成用户指令。'
                        '在指令调用前先检查用户是否已经成功执行此指令，若已成功执行，则不要重复调用。')
    tools: list = [{
        'name': 'image_extractor',
    }, {
        'name': 'image_description',
        'model': 'qwenvl-7b',
        'model_server': 'http://127.0.0.1:18002/v1',
        'api_key': 'EMPTY'
    }]
    agent_class: type = FnCallAgentExt