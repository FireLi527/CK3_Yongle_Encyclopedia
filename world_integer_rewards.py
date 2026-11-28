"""Upgrade recorded contributions without rerolls or guessed old rewards."""
from world_rules import POOLS, NEW_CATEGORIES, INTEGER_REWARD_UPGRADE, integer_reward, reward_roll_map

LEGACY_VERSION_VARIABLE = 'yongle_world_integer_rewards_v1'
VERSION_VARIABLE = 'yongle_world_integer_rewards_v2'


def roll_conversion(reward):
    mapping = reward_roll_map(reward)
    if not mapping:
        return ''
    return '\n'.join(
        f'    {"if" if index == 0 else "else_if"} = {{ limit = {{ var:yongle_world_roll_units = {old} }} set_variable = {{ name = yongle_world_roll_units value = {new} }} }}'
        for index, (old, new) in enumerate(mapping.items())) + '\n'


def upgrade_effect():
    # Use the existing book preparation path. Add exact differences from
    # surviving personal records; leave unattributed historical totals intact.
    text = '''yongle_world_upgrade_integer_rewards_effect = {
    if = {
        limit = { NOT = { has_variable = yongle_world_integer_rewards_v2 } }
        save_scope_as = yongle_world_integer_book
'''
    for cat, rewards in POOLS.items():
        if cat in NEW_CATEGORIES:
            continue  # No legacy records can exist for these categories.
        text += f'''        every_in_list = {{
            variable = yongle_world_people_{cat}
            limit = {{ NOT = {{ yongle_is_archive_keeper_trigger = yes }} }}
'''
        for i, reward in enumerate(rewards):
            if not integer_reward(reward):
                continue
            slot = f'{cat}_{i}'
            key = 'yongle_world_reward_' + slot
            for index, (old, new) in enumerate(INTEGER_REWARD_UPGRADE.items()):
                delta = new - old
                text += f'''            {'if' if index == 0 else 'else_if'} = {{
                limit = {{ {key}_recorded = {old} }}
                if = {{
                    limit = {{ is_alive = yes }}
                    set_variable = {{ name = {key} value = {new} }}
                    change_variable = {{ name = yongle_world_total_units add = {delta} }}
                }}
                else = {{
                    set_dead_character_variable = {{ name = {key} value = {new} years = 10000 }}
                    set_dead_character_variable = {{ name = yongle_world_total_units value = {{ value = yongle_world_total_units_recorded add = {delta} }} years = 10000 }}
                }}
                scope:yongle_world_integer_book = {{
                    # v1 already credited the book, but its dead-person writes
                    # failed without a duration. Repair that detail only.
                    if = {{
                        limit = {{ NOT = {{ has_variable = yongle_world_integer_rewards_v1 }} }}
                        change_variable = {{ name = yongle_world_score_{slot} add = {delta} }}
                    }}
                }}
            }}
'''
        text += '        }\n'
    text += '''        set_variable = { name = yongle_world_integer_rewards_v1 value = 1 }
        set_variable = { name = yongle_world_integer_rewards_v2 value = 1 }
        yongle_world_refresh_modifiers_effect = yes
    }
}
'''
    return text
