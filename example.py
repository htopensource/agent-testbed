import argparse
import json
import os

from gui.base import get_example

MODEL_SERVER = 'http://127.0.0.1:18001/v1'
API_KEY = 'EMPTY'
MODEL_NAME = 'qwq:latest'

if __name__ == '__main__':
    parser = argparse.ArgumentParser(add_help=False)
    # parser.add_argument('--module-name', type=str, required=True, help='模块名')
    parser.add_argument('--example', type=str, required=True, help='模块名')
    parser.add_argument('--llm_endpoint', type=str, default='http://127.0.0.1:18001/v1', help='模块名')
    parser.add_argument('--model_name', type=str, default=None, help='模块名')
    parser.add_argument('--server_name', type=str, default='localhost', help='Host')
    parser.add_argument('--server_prot', default=7860, type=int)
    parser.add_argument('--share', action='store_true', default=False)
    parser.add_argument('--generate_cfg', type=str, default=None)
    parser.add_argument('--ext_tools', type=str, default=None)

    args = parser.parse_args()

    if args.generate_cfg:
        generate_cfg = json.loads(args.generate_cfg)
    else:
        generate_cfg = {}

    llm_cfg = {
        # 'model': 'qwq:latest',
        'model': args.model_name or MODEL_NAME,
        'model_server': args.llm_endpoint,
        'api_key': os.getenv('API_KEY', API_KEY),
        'generate_cfg': generate_cfg,
    }
    print(args)
    tools = [] if args.ext_tools is None else json.loads(args.ext_tools)
    instance=get_example(args.example, llm_cfg=llm_cfg, tools=tools)

    instance.run(server_name=args.server_name, server_prot=args.server_prot, share=args.share)
