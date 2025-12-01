from typing import Optional, Dict, Union, List

from qwen_agent.llm.schema import ContentItem
from qwen_agent.tools import BaseTool
from qwen_agent.tools.base import register_tool


@register_tool('search_biz_data')
class SearchBizData(BaseTool):
    description = '获取对应商品的在指定时间范围内的销售数据'
    parameters = [
        {
            'name': 'item',
            'type': 'string',
            'description': '商品名称，例如`乌龙茶`、`咖啡杯`等具体的商品名',
            'required': True
        },
        {
            'name': 'start_time',
            'type': 'string',
            'description': '开始时间，字符串形式满足%Y-%m-%d %M:%H:%S',
            'required': True
        },
        {
            'name': 'end_time',
            'type': 'string',
            'description': '结束时间，字符串形式满足%Y-%m-%d %M:%H:%S',
            'required': False
        }
    ]

    def __init__(self, cfg: Optional[Dict] = None):
        super().__init__(cfg)

        import pandas as pd
        self.items = pd.read_excel('../resources/item_sales.xlsx', sheet_name='items')
        self.item_sales = pd.read_excel('../resources/item_sales.xlsx', sheet_name='sales')


    def call(self, params: Union[str, dict], **kwargs) -> Union[str, list, dict, List[ContentItem]]:
        params = self._verify_json_format_args(params)

        item_name = params['item']
        start_at = params['start_time']
        end_at = params['end_time']
        chk_item = self.items[self.items['商品名称'] == item_name]
        if len(chk_item['商品名称'].values) == 0:
            raise ValueError(f'本超市没有对外销售{item_name}')

        sales = self.item_sales[self.item_sales['商品名称'] == item_name]
        sales = sales[sales['销售时间'] > start_at]
        if end_at:
            sales = sales[sales['销售时间'] < end_at]

        return sales.to_markdown(index=False)
