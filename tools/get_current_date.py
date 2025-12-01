from datetime import datetime
from typing import Union, List

from qwen_agent.llm.schema import ContentItem
from qwen_agent.tools.base import register_tool

from qwen_agent_ext.tools.extensions import BaseToolExt


@register_tool('get_current_date')
class CurrentDateGetter(BaseToolExt):
    description = '获取系统当前时间'
    def call(self, params: Union[str, dict], **kwargs) -> Union[str, list, dict, List[ContentItem]]:
        testbed = self.get_testbed(kwargs['messages'])
        return datetime.now().strftime('%Y-%m-%d %H:%M:%S')