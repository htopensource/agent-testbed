import re
from typing import Optional, Dict, Union

from qwen_agent.tools.base import register_tool, BaseTool
from qwen_agent.tools.simple_doc_parser import PARSER_SUPPORTED_FILE_TYPES
from qwen_agent.utils.utils import get_file_type, sanitize_chrome_file_path


@register_tool('cust_doc_reader')
class CustDocReader(BaseTool):
    description = '通过文件url读取文件内容的工具'
    parameters = [{
        'name': 'url',
        'type': 'string',
        'description': '待解析的文件的路径，可以是一个本地路径或可下载的http(s)链接',
        'required': True
    }
    ]

    def __init__(self, cfg: Optional[Dict] = None):
        super().__init__(cfg)

    def call(self, params: Union[str, dict], **kwargs) -> dict:
        print('CALLL=====================================')
        params = self._verify_json_format_args(params)

        path = params['url']

        f_type = get_file_type(path)
        if f_type in PARSER_SUPPORTED_FILE_TYPES:
            if path.startswith('https://') or path.startswith('http://') or re.match(
                    r'^[A-Za-z]:\\', path) or re.match(r'^[A-Za-z]:/', path):
                path = path
            else:
                path = sanitize_chrome_file_path(path)

            if f_type == 'docx':
                parsed_content = parse_word(path, False)
            else:
                raise ValueError(f'Does not support {f_type}')
            return parsed_content
        raise ValueError(f'Does not support {f_type}')


def parse_word(docx_path: str, extract_image: bool = False):
    if extract_image:
        raise ValueError('Currently, extracting images is not supported!')

    from docx import Document
    doc = Document(docx_path)

    content = []
    for para in doc.paragraphs:
        # content.append({'text': para.text})
        content.append(para.text)

    for table in doc.tables:
        tbl = []
        for row in table.rows:
            tbl.append('|' + '|'.join([cell.text for cell in row.cells]) + '|')
        tbl = '\n'.join(tbl)
        # content.append({'table': tbl})
        content.append(tbl)

    # Due to the pages in Word are not fixed, the entire document is returned as one page
    return '\n'.join(content)