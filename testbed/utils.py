import tiktoken

def num_tokens_from_str(content: str, encoding_name: str='gpt2') -> int:
    encoding = tiktoken.get_encoding(encoding_name)
    num_tokens = len(encoding.encode(content))
    return num_tokens