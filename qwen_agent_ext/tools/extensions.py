import copy
import json
from abc import abstractmethod
from typing import Optional, Union, List, Literal, Any

import requests
from pydantic import BaseModel
from qwen_agent.llm.schema import ContentItem
from qwen_agent.tools import BaseTool
from qwen_agent.tools.base import is_tool_schema

from testbed.testbed import Testbed

MULTIPART_FORM_DATA = 'multipart/form-data'
APPLICATION_JSON = 'application/json'


class BaseToolExt(BaseTool):

    def __init__(self, cfg: Optional[dict] = None):
        super().__init__(cfg=cfg)


    @abstractmethod
    def call(self, params: Union[str, dict], **kwargs) -> Union[str, list, dict, List[ContentItem]]:
        pass

    def get_testbed(self, messages):
        assert len(messages) == 0 or 'function_call' not in messages[-1], 'Error in calling function'
        agent_name = messages[-1].name
        return Testbed.new_item(agent_name, self.name)


class ExternalApi(BaseModel):
    endpoint: str
    method: Literal['GET','POST','PUT','DELETE']
    headers: dict
    ext_headers: list
    input_schema: Union[str|dict]

    def call(self, **kwargs):
        url = f'{self.endpoint}'.format(**kwargs)
        headers = self._merge_request_headers(**kwargs)
        inputs = self._generate_params(**kwargs)

        if self.method.upper() == 'GET':
            response = requests.get(url, headers=headers, params=inputs)
        elif self.method.upper() == 'POST':
            content_type = headers.get('Content-Type')
            data = None
            json_data = None
            if APPLICATION_JSON == content_type:
                json_data = inputs
            elif MULTIPART_FORM_DATA == content_type:
                data = inputs
            response = requests.post(url, headers=headers, data=data, json=json_data)

        return response.text


    def _generate_params(self, **kwargs):
        query_params = {}
        if 'object' == self.input_schema.get('type') and self.input_schema.get('properties'):
            json_data = {}
            for key, value in self.input_schema['properties'].items():
                json_data[key] = kwargs.get(key, None)
            return json_data
        else:
            for k,v in self.input_schema.items():
                if k in kwargs:
                    query_params[k] = kwargs[k]
            return query_params

    def _merge_request_headers(self, **kwargs):
        headers = copy.deepcopy(self.headers)
        for k in (self.ext_headers or []):
            if k in kwargs:
                headers[k] = kwargs[k]
        return headers


class ExternalApiTool(BaseToolExt):
    def __init__(self, cfg: Optional[dict] = None):
        self.name = cfg.get('name', self.__class__.__name__)
        super().__init__(cfg)
        self.description = self.cfg.get('description', None)
        assert self.description, f'工具`{self.name}`缺少`description`信息'
        self.parameters = self.cfg.get('parameters', [])
        self.output_format: Literal['json','string'] = 'string'
        self.external_api = ExternalApi(**self.cfg.get('external_api'))


    def call(self, params: Union[str, dict], **kwargs) -> Union[str, list, dict, List[ContentItem]]:
        params_json = self._verify_json_format_args(params)

        merged_params = {**kwargs, **params_json}
        merged_params.pop('messages')

        result = self.external_api.call(**merged_params)

        if 'json' == self.output_format:
            return json.loads(result)
        else:
            return result