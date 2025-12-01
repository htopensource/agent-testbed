import json
import os
import re
from typing import Union, List, Optional, Dict, Iterator

import pymupdf4llm
import requests

from qwen_agent.llm.schema import ContentItem, USER
from qwen_agent.tools import BaseTool
from qwen_agent.tools.base import register_tool


@register_tool('image_extractor')
class ImageExtractor(BaseTool):
    description = '图片提取工具。使用此工具可以将PDF中的图片保存至指定目录，返回保存后的图片相对路径。'
    parameters = [{
        'name': 'url',
        'type': 'string',
        'description': '待解析的文件的路径，可以是一个本地路径或可下载的http(s)链接',
        'required': True
    }]

    def __init__(self, cfg: Optional[Dict] = None):
        super().__init__(cfg)
        self.image_dir = cfg.get('image_dir', f'./static/tools/images/{self.name}')
        os.makedirs(self.image_dir, exist_ok=True)
        self.oss_enabled = cfg.get('oss_endpoint', False)
        if self.cfg.get('oss_endpoint'):
            self.oss_endpoint = cfg.get('oss_endpoint', None)
        if self.oss_enabled and self.oss_endpoint is None:
            raise ValueError('Please provide the OSS endpoint when `oss_enabled = True`')

    def call(self, params: Union[str, dict], **kwargs) -> Union[str, list, dict, List[ContentItem], Iterator[str]]:
        params = self._verify_json_format_args(params)

        # url参数通常无法正确传递文件的目录，因此从messages中再取一次文件
        path = params['url']
        if not os.path.exists(path):
            for msg in reversed(kwargs["messages"]):
                if msg.role == USER and isinstance(msg.content, list):
                    for ct in msg.content:
                        if ct.type == 'file':
                            path = ct.file
                            break

        assert os.path.exists(path), f'Can not access to file {path}'
        md_content = pymupdf4llm.to_markdown(doc=path,
                                             page_chunks=True,
                                             write_images=True,
                                             image_path=self.image_dir,
                                             image_format="png",
                                             dpi=200)
        file_images = []
        for ct in md_content:
            if ct['images'] and len(ct['images']):
                images = re.findall(r'!\[[^\]]*\]\(([^)]*)\)', ct['text'])
                if self.oss_enabled:
                    file_images.extend([self._upload(img) for img in images])
                    for img in images:
                        os.remove(img)
                else:
                    file_images.extend(images)
        image_paths = "\n".join(file_images)
        return f'[SUCCESS] 执行成功。图片路径为: {image_paths}'
        # return file_images

    def _upload(self, image):
        if os.path.exists(image):
            ext = os.path.splitext(image)[-1]
            filename = os.path.split(image)[-1]
            files = {'file': (filename, open(image, 'rb'), f'image/{ext[1:]}')}
            data = {'objName': filename}
            resp = requests.post(self.oss_endpoint, data=data, files=files)
            resp_json = json.loads(resp.text)
            file_url = resp_json['data']['data']['fileUrl']
            # os.remove(image)
        return f'"url": "{file_url}"'
