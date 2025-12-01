import json
import os
import pprint
import re
import time
from datetime import datetime
from typing import List, Optional, Union

import pandas as pd
from openpyxl.styles import Font, Color
from openpyxl.workbook import Workbook
from qwen_agent.agents.user_agent import PENDING_USER_INPUT
from qwen_agent.gui.gradio_utils import format_cover_html
from qwen_agent.gui.utils import convert_fncall_to_text, convert_history_to_chatbot, get_avatar_image
from qwen_agent.llm.schema import AUDIO, CONTENT, FILE, IMAGE, NAME, ROLE, USER, Message
from qwen_agent.log import logger
from qwen_agent.utils.utils import print_traceback

from qwen_agent_ext.base_ext import AgentDescriber, init_agent_bot
from testbed.testbed import Testbed
from qwen_agent.gui.gradio_dep import gr, mgr, ms

class CustWebUI:
    """A Common chatbot application for agents."""

    def __init__(self, agent: Union[AgentDescriber, List[AgentDescriber]], chatbot_config: Optional[dict] = None):
        """
        Initialization the chatbot.

        Args:
            agent: The agents or a list of agents,
                supports various types of agents such as Assistant, GroupChat, Router, etc.
            chatbot_config: The chatbot configuration.
                Set the configuration as {'user.name': '', 'user.avatar': '', 'agents.avatar': '', 'input.placeholder': '', 'prompt.suggestions': []}.
        """
        chatbot_config = chatbot_config or {}

        if isinstance(agent, list):
            self.agent_list = agent
            self.agent_hub = None
        else:
            self.agent_list = [agent]
            self.agent_hub = None

        user_name = chatbot_config.get('user.name', 'user')
        self.user_config = {
            'name': user_name,
            'avatar': chatbot_config.get(
                'user.avatar',
                get_avatar_image(user_name),
            ),
        }

        self.agent_config_list = [{
            'name': agent.display_name,
            'avatar': chatbot_config.get(
                'agents.avatar',
                get_avatar_image(agent.name),
            ),
            'description': agent.description or "I'm a helpful assistant.",
        } for agent in self.agent_list]

        self.input_placeholder = chatbot_config.get('input.placeholder', '跟我聊聊吧～')
        # self.prompt_suggestions = chatbot_config.get('prompt.suggestions', [])
        self.verbose = chatbot_config.get('verbose', False)

    """
    Run the chatbot.

    Args:
        messages: The chat history.
    """

    def run(self,
            messages: List[Message] = None,
            share: bool = False,
            server_name: str = None,
            server_port: int = None,
            concurrency_limit: int = 10,
            enable_mention: bool = False,
            **kwargs):
        self.run_kwargs = kwargs

        customTheme = gr.themes.Default(
            primary_hue=gr.themes.utils.colors.blue,
            radius_size=gr.themes.utils.sizes.radius_none,
        )

        with gr.Blocks(
                css=os.path.join(os.path.dirname(__file__), 'assets/appBot.css'),
                theme=customTheme,
        ) as demo:
            history = gr.State([])
            with ms.Application():
                with gr.Row(elem_classes='container'):
                    with gr.Column(scale=5):
                        chatbot = mgr.Chatbot(value=convert_history_to_chatbot(messages=messages),
                                              avatar_images=[ self.user_config, self.agent_config_list, ],
                                              avatar_image_width=80, flushing=False, show_copy_button=True, height=800)

                        input = mgr.MultimodalInput(placeholder=self.input_placeholder,)

                    with gr.Column(scale=4):
                        agent_selector = gr.Dropdown(
                            [(agent.name, i) for i, agent in enumerate(self.agent_list)],
                            label='Agents', info='选择一个Agent',value=0,interactive=True,
                        )
                        _agent_cfg, _tool_cfg = self.get_configs(agent_selector.value)
                        with gr.Tab('统计信息', elem_id='chat-tab'):
                            with gr.Row():
                                clear = gr.Button('清理')
                                export_btn = gr.Button('生成报告')
                            report_output = gr.File(value=None, visible=False)
                            export_btn.click(self.gen_report, inputs=[agent_selector], outputs=report_output)
                            statistic = self._create_statistic_block(agent_selector.value)
                            clear.click(self.clear_click, [agent_selector], [statistic])

                        with gr.Tab('Agent Config', elem_id='chat-tab'):
                            agent_cfg = gr.TextArea(lines=10, show_label=False, value=_agent_cfg, interactive=True)
                        with gr.Tab('Tools Config', elem_id='chat-tab'):
                            tools_cfg = gr.TextArea(lines=10, show_label=False, value=_tool_cfg, interactive=True)
                    agent_selector.change(
                        fn=self.change_agent,
                        inputs=[agent_selector],
                        # outputs=[agent_selector, agent_info_block, agent_plugins_block],
                        outputs=[agent_selector, agent_cfg, tools_cfg, statistic, chatbot, history],
                        queue=False,
                    )
                input_promise = input.submit(
                    fn=self.add_text,
                    inputs=[input, chatbot, history],
                    outputs=[input, chatbot, history],
                    queue=False,
                )
                input_promise = input_promise.then(
                    self.agent_run,
                    [chatbot, history, statistic, agent_selector, agent_cfg, tools_cfg],
                    [chatbot, history, statistic, agent_selector, agent_cfg, tools_cfg],
                )
                input_promise.then(self.flushed, None, [input])

            demo.load(None)

        demo.queue(default_concurrency_limit=concurrency_limit).launch(share=share,
                                                                       server_name=server_name,
                                                                       server_port=server_port)
    def gen_report(self, agent_index):
        _agent_name = self.agent_list[agent_index or 0].name
        _testbed = Testbed.get_testbed(_agent_name, create=False)
        if _testbed:
            wb = Workbook()
            ws = wb.active

            ws.title = f'{_agent_name} Report'
            row = 1

            ws.append(['Max CPU Utilization (%)', f'{_testbed.cpu_statistic.cpu_percent}%'])
            ws[f'A{row}'].font = Font(bold=True)
            row += 1
            ws.append([f"{'Memory Used (M)', '{:.2f}'.format(_testbed.cpu_statistic.memory_used/1024/1024)}"])
            ws[f'A{row}'].font = Font(bold=True)
            row += 1

            if _testbed.gpu_statistics:
                ws.append([])
                row += 1
                ws.append(['GPU Statistics'])
                ws[f'A{row}'].font = Font(bold=True)
                row += 1
                ws.append(['Device', 'GPU Utilization (%)', 'GPU Memory Utilization (%)', 'GPU Memory Used (MiB)'])
                ws[f'A{row}'].font = Font(bold=True)
                ws[f'B{row}'].font = Font(bold=True)
                ws[f'C{row}'].font = Font(bold=True)
                ws[f'D{row}'].font = Font(bold=True)
                row += 1

            for k,v in _testbed.gpu_statistics.items():
                ws.append([v.device, v.gpu_utilization, v.gpu_memory_utilization, v.gpu_memory_used])
                row += 1

            ws.append([])
            row += 1
            ws.append(['Agent Performance'])
            ws[f'A{row}'].font = Font(bold=True, size=13, color='FF0000')
            row += 1

            perf_headers = ['No.', 'Action', 'Duration (s)', 'Input Tokens', 'First Tokens', 'First-Token Duration (s)', 'Output Tokens', 'Total Tokens', 'Output Throughput (tok/s)']
            ws.append(perf_headers)
            last_col = chr(ord('A')+len(perf_headers))
            for cell in ws[f'A{row}:{last_col}{row}'][0]:
                cell.font = Font(bold=True)
            row += 1

            for item in _testbed.items:
                ws.append([item.index, item.key, f'{"{:.2f}".format(item.duration)}',
                           item.input_tokens, item.first_tokens, f'{"{:.2f}".format(item.first_duration)}',
                           item.output_tokens, item.total_tokens, item.output_throughput])
                row += 1
            rpt_dir = './workspace/testbed/'
            os.makedirs(rpt_dir, exist_ok=True)
            rpt_path = os.path.join(rpt_dir, f'{_agent_name}_{datetime.now().strftime("%Y%m%d%H%M%S")}.xlsx')
            wb.save(rpt_path)
            return gr.File(value=rpt_path, visible=True, height=38)
        return None

    def get_configs(self, agent_index):
        _agent = self.agent_list[agent_index or 0]
        _agent_cfg = json.dumps(_agent.llm_cfg, indent=4, ensure_ascii=False)
        _tools_cfg = json.dumps(_agent.tools, indent=4, ensure_ascii=False)
        return _agent_cfg, _tools_cfg

    def change_agent(self, agent_selector):
        _agent_cfg, _tools_cfg = self.get_configs(agent_selector)
        agent_cfg = _agent_cfg
        tools_cfg = _tools_cfg
        yield agent_selector, agent_cfg, tools_cfg, self._create_statistic_block(agent_selector), [], []

    def clear_click(self, _agent_selector):
        agent_name = self.agent_list[_agent_selector].name
        Testbed.remove(agent_name)
        return self._create_statistic_block(_agent_selector)

    def add_text(self, _input, _chatbot, _history):
        _history.append({
            ROLE: USER,
            CONTENT: [{
                'text': _input.text
            }],
        })

        if self.user_config[NAME]:
            _history[-1][NAME] = self.user_config[NAME]

        if _input.files:
            for file in _input.files:
                if file.mime_type.startswith('image/'):
                    _history[-1][CONTENT].append({IMAGE: 'file://' + file.path})
                elif file.mime_type.startswith('audio/'):
                    _history[-1][CONTENT].append({AUDIO: 'file://' + file.path})
                else:

                    _history[-1][CONTENT].append({FILE: file.path})
        _chatbot.append([_input, None])

        from qwen_agent.gui.gradio_dep import gr

        yield gr.update(interactive=False, value=None), _chatbot, _history

    def init_agent(self, _agent_index, _llm_cfg, _tools):
        _agent_runner = self.agent_list[_agent_index]
        ext_llm_cfg = json.loads(_llm_cfg)
        ext_tools = json.loads(_tools)
        _agent_runner.init_bot(ext_llm_cfg, ext_tools)
        yield _agent_runner, _llm_cfg, _tools

    def add_mention(self, _chatbot, _agent_selector):
        if len(self.agent_list) == 1:
            yield _chatbot, _agent_selector

        query = _chatbot[-1][0].text
        match = re.search(r'@\w+\b', query)
        if match:
            _agent_selector = self._get_agent_index_by_name(match.group()[1:])

        agent_name = self.agent_list[_agent_selector].name

        if ('@' + agent_name) not in query and self.agent_hub is None:
            _chatbot[-1][0].text = '@' + agent_name + ' ' + query

        yield _chatbot, _agent_selector

    # @monitor_generator_res()
    def agent_run(self, _chatbot, _history, _statistic, _agent_selector=None, _llm_cfg=None, _tools=None):
        if self.verbose:
            logger.info('agent_run input:\n' + pprint.pformat(_history, indent=2))

        num_input_bubbles = len(_chatbot) - 1
        num_output_bubbles = 1
        _chatbot[-1][1] = [None for _ in range(len(self.agent_list))]
        assert _agent_selector or _agent_selector==0, 'Please choose Agent'
        agent_runner = self.agent_list[_agent_selector or 0]
        ext_llm_cfg = json.loads(_llm_cfg)
        ext_tools = json.loads(_tools)
        # agent_runner.init_bot(ext_llm_cfg=ext_llm_cfg, ext_tools=ext_tools)
        agent_bot = init_agent_bot(agent_runner, ext_llm_cfg, ext_tools)
        # if self.agent_hub:
        #     agent_runner = self.agent_hub
        responses = []
        for responses in agent_bot.run(_history, **self.run_kwargs):
            if not responses:
                continue
            if responses[-1][CONTENT] == PENDING_USER_INPUT:
                logger.info('Interrupted. Waiting for user input!')
                break

            display_responses = []
            try:
                display_responses = convert_fncall_to_text(responses)
                if not display_responses:
                    continue
                if display_responses[-1][CONTENT] is None:
                    continue
            except Exception as ex:
                print(ex)
                raise ex

            while len(display_responses) > num_output_bubbles:
                # Create a new chat bubble
                _chatbot.append([None, None])
                _chatbot[-1][1] = [None for _ in range(len(self.agent_list))]
                num_output_bubbles += 1

            assert num_output_bubbles == len(display_responses)
            assert num_input_bubbles + num_output_bubbles == len(_chatbot)

            for i, rsp in enumerate(display_responses):
                agent_index = self._get_agent_index_by_name(rsp[NAME])
                _chatbot[num_input_bubbles + i][1][agent_index] = rsp[CONTENT]
            # _statistic = Testbed.get_testbed(agent_runner.name).to_str()
            if len(self.agent_list) > 1:
                _agent_selector = agent_index
            # yield _chatbot, _history, _statistic, _agent_selector, _llm_cfg, _tools
            yield _chatbot, _history, self._create_statistic_block(agent_index), _agent_selector, _llm_cfg, _tools

        if responses:
            _history.extend([res for res in responses if res[CONTENT] != PENDING_USER_INPUT])

        yield _chatbot, _history, self._create_statistic_block(agent_index), _agent_selector, _llm_cfg, _tools

        if self.verbose:
            logger.info('agent_run response:\n' + pprint.pformat(responses, indent=2))

    def flushed(self):
        from qwen_agent.gui.gradio_dep import gr

        return gr.update(interactive=True)

    def _get_agent_index_by_name(self, agent_name):
        if agent_name is None:
            return 0

        try:
            agent_name = agent_name.strip()
            for i, agent in enumerate(self.agent_list):
                if agent.name == agent_name:
                    return i
            return 0
        except Exception:
            print_traceback()
            return 0

    def _create_agent_info_block(self, agent_index=0):
        from qwen_agent.gui.gradio_dep import gr

        agent_config_interactive = self.agent_config_list[agent_index]

        return gr.HTML(
            format_cover_html(
                bot_name=agent_config_interactive['name'],
                bot_description=agent_config_interactive['description'],
                bot_avatar=agent_config_interactive['avatar'],
            ))

    def _create_agent_plugins_block(self, agent_index=0):
        from qwen_agent.gui.gradio_dep import gr

        agent_interactive = self.agent_list[agent_index]

        if agent_interactive.function_map:
            capabilities = [key for key in agent_interactive.function_map.keys()]
            return gr.CheckboxGroup(
                label='插件',
                value=capabilities,
                choices=capabilities,
                interactive=False,
            )

        else:
            return gr.CheckboxGroup(
                label='插件',
                value=[],
                choices=[],
                interactive=False,
            )

    def _get_agent_configs(self, _agent_selector):
        agent_runner = self.agent_list[_agent_selector.value or 0]
        return agent_runner.llm_cfg

    def _create_statistic_block(self, _agent_selector):
        # from qwen_agent.gui.gradio_dep import gr
        agent_name = self.agent_list[_agent_selector].name
        testbed = Testbed.get_testbed(agent_name, create=False)
        html = f'''<style>
  .statistic_table table, th, td {{
    border: 1px solid black; /* 设置边框 */
  }}
  .statistic_table table {{
    background-color: #f2f2f2; /* 设置表格背景色 */
    width: 100%; /* 设置表格宽度 */
  }}
  .statistic_table th, td {{
    background-color: white; /* 设置单元格背景色 */
    text-align: center; /* 水平居中对齐 */
    vertical-align: middle; /* 垂直居中对齐 */
    padding: 2px; /* 设置内边距 */
  }}
</style>
'''
        html += f"<h3>CPU Info</h3>"
        if testbed:
            html += (f"<p>CPU={ testbed.cpu_statistic.cpu_percent}%, "
                     f"内存使用量={'{:.2f}'.format(testbed.cpu_statistic.memory_used/1024/1024)}M</p>")
        html += f"<h3>GPU Info</h3>"
        if testbed:
            for k,v in testbed.gpu_statistics.items():
                html += (f"<p>设备={k}, GPU利用率={v.gpu_utilization}%, GPU显存利用率={v.gpu_memory_utilization}, "
                     f"GPU显存使用量={v.gpu_memory_used}M</p>")
        html += ('<div class="statistic_table">'
                 '<table>'
                 '<th>序号</th>'
                 '<th>名称</th>'
                 '<th>耗时(s)</th>'
                 '<th>输入Tokens</th>'
                 '<th>首字Tokens</th>'
                 '<th>首字延时(s)</th>'
                 '<th>输出Tokens</th>'
                 '<th>总Tokens</th>'
                 '<th>吞吐量(tok/s)</th>')
        if testbed:
            for item in testbed.items:
                html += (f'<tr>'
                         f'<td>{item.index}</td><td>{item.key}</td>'
                         f'<td>{"{:.2f}".format(item.duration)}</td>'
                         f'<td>{item.input_tokens}</td>'
                         f'<td>{item.first_tokens}</td>'
                         f'<td>{"{:.2f}".format(item.first_duration)}</td>'
                         f'<td>{item.output_tokens}</td>'
                         f'<td>{item.total_tokens}</td>'
                         f'<td>{item.output_throughput}</td>'
                         f'</tr>')
            html += '</table></div>'
        # print(html)
        return gr.HTML(html)