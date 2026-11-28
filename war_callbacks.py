"""Append-only dispatch into rootless events; never execute on an expired CB."""
CALLBACKS = (
    (2, 'on_war_won_attacker', 'yongle_world_record_rebel_victory', True),
    (3, 'on_war_won_defender', 'yongle_world_record_rebel_defeat', False),
    (4, 'on_war_white_peace', 'yongle_world_record_rebel_white_peace', False),
)


def event_id(index):
    return f'yongle_war_history.{index:04d}'


def render_rebel_callbacks():
    return '\n'.join(f'''
{native} = {{ on_actions = {{ {child} }} }}
{child} = {{
    # No trigger/effect here: even an untyped block validates the old CB root.
    events = {{ {event_id(index)} }}
}}
''' for index, native, child, _ in CALLBACKS)


def render_rebel_events():
    parts = ['namespace = yongle_war_history\n']
    for index, _, _, victory in CALLBACKS:
        flags = 'add_character_flag = yongle_world_rebel_leader'
        if victory:
            flags += '\n                        add_character_flag = yongle_world_successful_rebel'
        parts.append(f'''
{event_id(index)} = {{
    scope = none
    hidden = yes
    immediate = {{
        scope:attacker ?= {{
            if = {{
                limit = {{
                    is_alive = yes
                    NOT = {{ yongle_is_archive_keeper_trigger = yes }}
                }}
                if = {{
                    limit = {{ exists = scope:war }}
                    if = {{
                        limit = {{ scope:war = {{ using_civil_war_cb_trigger = yes }} }}
                        {flags}
                    }}
                }}
            }}
        }}
    }}
}}
''')
    return '\n'.join(parts)
