import argparse
import os
from typing import Optional

from qwen_agent.agents import FnCallAgent

from gui.base import GradioUIExample, register_example, merge_tools
from qwen_agent_ext.gui import CustWebUI
from tools import __all__


@register_example('ExtractImagesFromPdf')
class ExtractImagesFromPdf(GradioUIExample):
    tools = [{
        'name': 'image_extractor',
    }, {
        'name': 'image_content_extractor',
        'model': 'qwen2half_vl_7b',
        'model_server': 'http://127.0.0.1:18002/v1',
        'api_key': 'EMPTY'
    }]

    def __init__(self, llm_cfg, tools):
        super().__init__(llm_cfg)
        merge_tools(self.tools, ext_tools=tools)

    def run(self, sys_prompt: Optional[str] = None, server_name: Optional[str] = None,
            server_prot: Optional[int] = None, share: Optional[bool] = None, **kwargs):
        bot = self.init_agent_service(sys_prompt)
        chatbot_config = {
            'prompt.suggestions': [
                '请提取文件中的图片',
            ]
        }
        CustWebUI(
            bot,
            chatbot_config=chatbot_config,
        ).run(server_name=server_name, server_prot=server_prot, share=share, debug=True, streamly_tools=False)


    def init_agent_service(self, sys_prompt: Optional[str] = None):
        system = sys_prompt or ('你是一个文件处理助手。请认真理解用户需求，执行文件处理操作。'
              # '# 然后必须调用`final_result`工具来做文件最终处理'
        )
        bot = FnCallAgent(
            llm=self.llm_cfg,
            name='PDF图片处理助手',
            description='将PDF中的图片进行处理',
            system_message=system,
            function_list=self.tools,
        )
        return bot


if __name__ == '__main__':
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('--server-name', type=str, default='0.0.0.0', help='Host')
    parser.add_argument('--server_prot', default=7860, type=int)
    parser.add_argument('--share', action='store_true', default=False)

    args = parser.parse_args()

    MODEL_SERVER = 'http://127.0.0.1:18001/v1'
    API_KEY = 'EMPTY'
    MODEL_NAME = 'qwq_32b_awq'
    # MODEL_NAME = 'qwq:latest'

    llm_cfg = {
        # 'model': 'qwq:latest',
        'model': MODEL_NAME,
        'model_server': MODEL_SERVER,
        'api_key': API_KEY,
        'generate_cfg': {
            'fncall_prompt_type': 'qwen',
            # 'temperature': 0.8
        },
    }
    tools = [
        {
            'name': 'image_content_extractor',
            'model': 'qwen2half_vl_7b',
            'model_server': 'http://127.0.0.1:18002/v1',
            'api_key': 'EMPTY'
        }]
    instance=ExtractImagesFromPdf(llm_cfg, tools=tools)
    instance.run(llm_cfg, server_name=args.server_name, server_prot=args.server_prot, share=args.share)

