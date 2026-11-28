"""Bounded event menus for military study selection."""
from textwrap import indent


PAGE_SIZE = 6


def page_ids(entry, count):
    if count <= PAGE_SIZE:
        return [entry]
    namespace, number = entry.split('.')
    start = int(number)
    page_count = (count + PAGE_SIZE - 1) // PAGE_SIZE
    if start + 1000 * page_count > 9999:
        raise ValueError(f'Too many military study pages for {entry}')
    return [f'{namespace}.{start + 1000 * page:04d}' for page in range(1, page_count + 1)]


def first_available(pages):
    return '\n'.join(
        f'{"if" if index == 0 else "else_if"} = {{ limit = {{ {available} }} trigger_event = {event} }}'
        for index, (event, available) in enumerate(pages))


def navigation(name, pages):
    if not pages:
        return ''
    available = ' '.join(check for _, check in pages)
    dispatch = indent(first_available(pages), ' ' * 12)
    return f'''
    option = {{
        name = {name}
        trigger = {{ OR = {{ {available} }} }}
        hidden_effect = {{
{dispatch}
        }}
    }}'''


def render_pages(entry, rows, header, footer):
    if len(rows) <= PAGE_SIZE:
        options = '\n'.join(option for _, option in rows)
        return [f'{entry} = {{\n{header}\n{options}\n{footer}\n}}']

    chunks = [rows[offset:offset + PAGE_SIZE] for offset in range(0, len(rows), PAGE_SIZE)]
    ids = page_ids(entry, len(rows))
    pages = [(event, 'OR = { ' + ' '.join(check for check, _ in chunk) + ' }')
             for event, chunk in zip(ids, chunks)]
    dispatch = indent(first_available(pages), ' ' * 8)
    events = [f'''{entry} = {{
    hidden = yes
    immediate = {{
{dispatch}
        else = {{ trigger_event = {ids[0]} }}
    }}
}}''']
    for index, (event, chunk) in enumerate(zip(ids, chunks)):
        options = '\n'.join(option for _, option in chunk)
        previous = navigation('yongle_world_previous_page', pages[:index][::-1])
        following = navigation('yongle_world_next_page', pages[index + 1:])
        events.append(f'{event} = {{\n{header}\n{options}{previous}{following}\n{footer}\n}}')
    return events
