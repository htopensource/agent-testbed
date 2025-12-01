from agents.base import register_agent
from qwen_agent_ext import AgentDescriber
from qwen_agent_ext.agents.assistant_ext import AssistantExt


# @register_agent('数据分析助手')
class DataAnalysisAgent(AgentDescriber):
    name = '数据分析助手'
    display_name = '数据分析助手'
    description = '你是一个聪明的数据分析助手，帮助用户对数据进行查询或分析。'
    agent_class = AssistantExt