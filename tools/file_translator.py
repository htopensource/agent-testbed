
import os
from datetime import datetime
from typing import Optional, Dict, Union, List, Iterator

from qwen_agent.llm.schema import ContentItem, USER
from qwen_agent.tools import SimpleDocParser
from qwen_agent.tools.base import register_tool
from qwen_agent.utils.tokenization_qwen import count_tokens
from qwen_agent.utils.utils import get_basename_from_url

from qwen_agent_ext.tools.extensions import BaseToolExt
from tools.translator import LlmTranslator


@register_tool('file_translator')
class FileTranslator(BaseToolExt):

    description = '文件翻译工具。将翻译结果保存至新的文件，并返回结果文件的地址。用户必须明确提供需要翻译的文件，以及翻译的目标语言。'
    parameters = [{
        'name': 'file_path',
        'type': 'string',
        'description': '待翻译的文件的路径，可以是一个本地路径或可下载的http(s)链接。',
        'required': True
    }, {
        'name': 'to_language',
        'type': 'string',
        "enum": ["zh", "en"],
        'description': '要翻译的目标语言。zh代表中文，en代表英文。',
        'required': True
    }]

    def __init__(self, cfg: Optional[Dict] = None):
        super().__init__(cfg)
        self.data_root = cfg.get('image_dir', f'./static/tools/files/{self.name}')
        os.makedirs(self.data_root, exist_ok=True)
        self.batch_size = cfg.get('batch_size') or 1000
        self.doc_extractor = SimpleDocParser({'structured_doc': True})
        trans_cfg = cfg.get('translator_cfg')
        self.translator = LlmTranslator(trans_cfg)

    def call(self, params: Union[str, dict], **kwargs) -> Union[str, list, dict, List[ContentItem]]:
        params = self._verify_json_format_args(params)

        # url参数通常无法正确传递文件的目录，因此从messages中再取一次文件
        path = params['file_path']
        if not os.path.exists(path):
            for msg in reversed(kwargs["messages"]):
                if msg.role == USER and isinstance(msg.content, list):
                    for ct in msg.content:
                        if ct.type == 'file':
                            path = ct.file
                            break

        assert os.path.exists(path), f'Can not access to file {path}'

        _record = self.doc_extractor.call(params={'url': path}, **kwargs)
        translated_result = []
        tran_params = {
            'to_language': params['to_language']
        }

        if isinstance(_record, list):
            _timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            _tokens = 0
            _ori_content = [ct.get('text', ct.get('table')) for x in _record for ct in x['content']]
            _contents = []
            try:
                for i, _content in enumerate(_ori_content):
                    _token = count_tokens(_content)
                    if _tokens + _token >= self.batch_size or (i == len(_ori_content) - 1):
                        if len(_contents) > 0 and _token >= self.batch_size:
                            tran_params['content'] = "".join(_contents)
                            resp = self.translator.call(tran_params, **kwargs)
                            translated_result.append(resp)
                            _contents.clear()

                        _contents.append(_content)
                        tran_params['content'] = "".join(_contents)
                        resp = self.translator.call(tran_params, **kwargs)
                        translated_result.append(resp)
                        _tokens = 0
                        _contents.clear()
                    else:
                        _tokens += _token
                        _contents.append(_content)
            except Exception as err:
                print(err)

        if len(translated_result) > 0:
            file_name = os.path.splitext(get_basename_from_url(path))[0] + f'{datetime.now().strftime("%Y%m%d%H%M%S")}.txt'
            path = os.path.join(self.data_root, file_name)
            with open(path, mode='w+', encoding='utf-8') as obj:
                obj.writelines(translated_result)
        return f'[SUCCESS] 执行成功。可通过以下链接下载翻译件：\n[点击查看]({path})'
