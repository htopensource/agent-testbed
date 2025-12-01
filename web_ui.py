import argparse
from typing import Optional

from agents.base import AGENT_REGISTRY
from qwen_agent_ext import CustWebUI
from agents import __all__
from qwen_agent_ext.llm.oai_ext import TextChatAtOAIExt
from qwen_agent_ext import register_external_api_as_tool
from tools import __all__


def _get_agents():
    return [v for k,v in AGENT_REGISTRY.items()]


def run(sys_prompt: Optional[str] = None, server_name: Optional[str] = None,
        server_port: Optional[int] = None, share: Optional[bool] = None, **kwargs):
    register_external_api_as_tool('oa_user_info')
    register_external_api_as_tool('oa_user_update')

    bots = _get_agents()
    chatbot_config = {
        'prompt.suggestions': [
            '请提取文件中的图片',
        ]
    }

    CustWebUI(
        bots,
        chatbot_config=chatbot_config,
    ).run(server_name=server_name, server_port=server_port, share=share, token="9876543210987654321==")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('--server_name', type=str, default='0.0.0.0', help='Host')
    parser.add_argument('--server_port', default=7860, type=int)
    parser.add_argument('--share', action='store_true', default=False)

    args = parser.parse_args()
    run(server_name=args.server_name, server_port=args.server_port)
