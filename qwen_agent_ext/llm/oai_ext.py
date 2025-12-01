from typing import Iterator, List

from openai import OpenAIError
from qwen_agent_ext.llm import TextChatAtOAI, ModelServiceError
from qwen_agent.llm.base import register_llm
from qwen_agent.llm.schema import Message, ASSISTANT

from testbed.testbed import Testbed


@register_llm('oai_ext')
class TextChatAtOAIExt(TextChatAtOAI):

    def _chat_stream(
        self,
        messages: List[Message],
        delta_stream: bool,
        generate_cfg: dict,
    ) -> Iterator[List[Message]]:
        messages = self.convert_messages_to_dicts(messages)
        try:
            print(f'****** Openai Request Messages: \n{messages}\n')
            first_chunk_received = False
            full_content = ''
            last_chunk = None
            agent_name = generate_cfg.pop('agent_name')
            testbed = Testbed.new_oai_item(agent_name, 'OpenAI Request')
            testbed.set_request(messages)
            response = self._chat_complete_create(model=self.model, messages=messages, stream=True, **generate_cfg)
            if delta_stream:
                for chunk in response:
                    last_chunk = chunk
                    if chunk.choices:
                        if hasattr(chunk.choices[0].delta,
                                   'reasoning_content') and chunk.choices[0].delta.reasoning_content:
                            full_content += chunk.choices[0].delta.reasoning_content
                            if full_content and not first_chunk_received:
                                first_chunk_received = True
                                testbed.first_response(full_content)
                            yield [
                                Message(role=ASSISTANT,
                                        content='',
                                        reasoning_content=chunk.choices[0].delta.reasoning_content)
                            ]
                        if hasattr(chunk.choices[0].delta, 'content') and chunk.choices[0].delta.content:
                            full_content += chunk.choices[0].delta.content
                            if full_content and not first_chunk_received:
                                first_chunk_received = True
                                testbed.first_response(full_content)
                            yield [Message(role=ASSISTANT, content=chunk.choices[0].delta.content)]
            else:
                full_response = ''
                full_reasoning_content = ''
                for chunk in response:
                    last_chunk = chunk
                    if chunk.choices:
                        if hasattr(chunk.choices[0].delta,
                                   'reasoning_content') and chunk.choices[0].delta.reasoning_content:
                            full_reasoning_content += chunk.choices[0].delta.reasoning_content
                        if hasattr(chunk.choices[0].delta, 'content') and chunk.choices[0].delta.content:
                            full_response += chunk.choices[0].delta.content
                        if full_response:
                            if len(full_response) <= 7 and full_response in ['/', '/t', '/th', '/thi', '/thin',
                                                                             '/think', '/think>']:
                                continue
                            if full_response.startswith('/think>'):
                                full_response = full_response[7:]

                        full_content = full_reasoning_content + full_response
                        if full_content and not first_chunk_received:
                            first_chunk_received = True
                            testbed.first_response(full_content)

                        yield [Message(role=ASSISTANT, content=full_response, reasoning_content=full_reasoning_content)]
            if last_chunk and last_chunk.usage:
                testbed.set_completion_tokens(last_chunk.usage.completion_tokens)
            else:
                testbed.full_response(full_content)
        except OpenAIError as ex:
            raise ModelServiceError(exception=ex)