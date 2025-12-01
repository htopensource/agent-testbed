import copy


def merge_tools(base_tools, ext_tools):
    _name = 'name'
    tools = copy.deepcopy(base_tools or [])
    for tool in ext_tools:
        if isinstance(tool, str) and tool not in tools:
            tools.append(tool)
        elif isinstance(tool, dict) and _name in tool:
            item = next((x for x in tools if isinstance(x, dict) and x[_name] == tool[_name]), {})
            if 'name' in item:
                new_item = {**item, **tool}
                tools.remove(item)
            else:
                new_item = tool
            tools.append(new_item)
    return tools