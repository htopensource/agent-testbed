import copy
from typing import Optional, Dict, Union

import openai
from qwen_agent.llm import ModelServiceError
from qwen_agent.tools import BaseTool
from qwen_agent.tools.base import register_tool

if openai.__version__.startswith('0.'):
    from openai.error import OpenAIError  # noqa
else:
    from openai import OpenAIError

@register_tool('llm_translator')
class LlmTranslator(BaseTool):
    description = "文本翻译工具"
    parameters = [
        {
            'name': 'content',
            'type': 'string',
            'description': '待翻译的文本内容',
            'required': True
        },
        {
            'name': 'to_language',
            'type': 'string',
            'description': '要翻译的目标语言。取值范围["zh", "en"]，"zh"表示要翻译成中文，"en"表示要翻译成英文',
            'required': True
        }
    ]

    def __init__(self, cfg: Optional[Dict] = None):
        super().__init__(cfg)
        self.model = cfg.get('model')
        self.api_kwargs = {}
        api_base = cfg.get('api_base')
        api_base = api_base or cfg.get('base_url')
        api_base = api_base or cfg.get('model_server')
        api_base = (api_base or '').strip()
        if api_base:
            self.api_kwargs['base_url'] = api_base

        api_key = cfg.get('api_key')
        api_key = (api_key or 'EMPTY').strip()
        if api_key:
            self.api_kwargs['api_key'] = api_key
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

    def call(self, params: Union[str, dict], **kwargs) -> Union[str, list, dict]:

        params = self._verify_json_format_args(params)
        msg_content = f'请将以下内容翻译为{params["to_language"]}，仅输出翻译结果，不要说多余的话。待翻译的内容如下：\n{params["content"]}'
        messages = [{
            'role': 'user',
            'content': msg_content
        }]
        try:
            response = self._chat_complete_create(model=self.model,
                                                  messages=messages,
                                                  stream=True,
                                                  **self.gen_cfg)
            _result = []
            for chunk in response:
                if chunk and chunk.choices[0].delta.content:
                    _result.append(chunk.choices[0].delta.content)
            return "".join(_result)
            # return "".join([chunk.choices[0].delta.content for chunk in response if chunk and chunk.choices[0].delta.content])
        except OpenAIError as ex:
            raise ModelServiceError(exception=ex)