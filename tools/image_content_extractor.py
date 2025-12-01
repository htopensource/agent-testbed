import base64
import copy
import os
import re
from typing import Optional, Dict, Union, List

import openai
from qwen_agent.llm import ModelServiceError
from qwen_agent.llm.schema import ContentItem
from qwen_agent.settings import DEFAULT_WORKSPACE
from qwen_agent.tools.base import register_tool, BaseTool
if openai.__version__.startswith('0.'):
    from openai.error import OpenAIError  # noqa
else:
    from openai import OpenAIError


@register_tool('image_description')
class ImageContentExtractor(BaseTool):
    description = '图片内容理解工具。利用多模态模型理解并抽取图片内容。'
    parameters = [{
        'name': 'image_path',
        'type': 'string',
        'description': '图片地址，可以是一个本地路径或可下载的http(s)链接',
        'required': True
    }]

    def __init__(self, cfg: Optional[Dict] = None):
        super().__init__(cfg)
        self.data_root = self.cfg.get('path', os.path.join(DEFAULT_WORKSPACE, 'tools', self.name))
        model = cfg.get('model', None)
        assert model
        self.model = model
        self.api_kwargs = {}
        api_base = cfg.get('api_base', cfg.get('base_url', cfg.get('model_server')))
        api_base = (api_base or '').strip()
        assert api_base
        self.api_kwargs['base_url'] = api_base

        api_key = cfg.get('api_key')
        api_key = (api_key or 'EMPTY').strip()
        self.api_kwargs['api_key'] = api_key
        self.delta_stream = cfg.get('delta_stream') or False

        self.gen_cfg = {}

        def _chat_complete_create(*args, **kwargs):
            # OpenAI API v1 does not allow the following args, must pass by extra_body
            extra_params = ['top_k', 'repetition_penalty']
            if any((k in kwargs) for k in extra_params):
                kwargs['extra_body'] = copy.deepcopy(kwargs.get('extra_body', {}))
                for k in extra_params:
                    if k in kwargs:
                        kwargs['extra_body'][k] = kwargs.pop(k)
            if 'request_timeout' in kwargs:
                kwargs['timeout'] = kwargs.pop('request_timeout')

            client = openai.OpenAI(**self.api_kwargs)
            return client.chat.completions.create(*args, **kwargs)

        self._chat_complete_create = _chat_complete_create

    def call(self, params: Union[str, dict], **kwargs) -> Union[str, list, dict, List[ContentItem]]:
        params = self._verify_json_format_args(params)
        image_path = params['image_path']

        assert os.path.exists(image_path) or re.match('^http(s?)://', image_path)
        image = self._get_image(image_path)
        prompt = '''你是一个聪明的助手，你能够以专业的角度描述这些图片。若图片中包含表格信息，请使用markdown格式输出图中的表格信息。'''
        messages = [{
            'role': 'user',
            'content': [{
                'type': 'text',
                'text': prompt
            }, { "type": "image_url", "image_url": {"url": image} },]
        }]

        try:
            response = self._chat_complete_create(model=self.model,
                                                  messages=messages,
                                                  stream=True,
                                                  **self.gen_cfg)
            result = "".join([chunk.choices[0].delta.content for chunk in response])
            return f'[SUCCESS] 执行成功。图片内容为：{result}'
        except OpenAIError as ex:
            raise ModelServiceError(exception=ex)

    def _get_image(self, image_url_or_path_or_base64):
        if (image_url_or_path_or_base64 is None
                or re.match('^data:image/(BMP|JPEG|JPG|PNG|TIFF|GIF|ICO|PSD);base64,',
                            image_url_or_path_or_base64, flags=re.IGNORECASE)
                or re.match('^http(s?)://', image_url_or_path_or_base64)):
            return image_url_or_path_or_base64

        elif os.path.exists(image_url_or_path_or_base64):
            with open(image_url_or_path_or_base64, "rb") as f:
                base64_image = base64.b64encode(f.read()).decode("utf-8")
            return f"data:image;base64,{base64_image}"
        else:
            return None