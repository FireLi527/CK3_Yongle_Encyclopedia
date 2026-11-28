"""Owner-validated debug resets of the two modifier sources on one encyclopedia."""
from world_rules import CATEGORIES, POOLS
from catalogue import RARITIES


def write_ledger_debug(write, zh, en):
    from localization_layout import LAYOUT
    entries = {
        'yongle_reset_decision_confirm': ('查看最终确认', 'Review Final Confirmation'),
        'yongle_reset_title': ('DEBUG · 清空大典记录', 'DEBUG: Reset Encyclopedia Effects'),
        'yongle_reset_cancel': ('取消清零。', 'Cancel the reset.'),
        'yongle_reset_world_desc': ('即将清空[yongle_reset_book.GetName]的画中世界：人物名录、人数、抽奖次数和累计修正全部归零，冷却清除。人物不会复活。\\n\\n若画中军在外，先收回并核验部队，再执行清空；请保持军事界面打开并推进日期。宝物收录名录、数量与属性不变。', 'Clear [yongle_reset_book.GetName]’s people, counts, draws, accumulated painted-world effects and cooldown. Characters are not revived.\\n\\nIf the host is out, its removal must be verified first. Keep the military view open and advance time. Artifact records and effects remain.'),
        'yongle_reset_artifacts_desc': ('即将清空[yongle_reset_book.GetName]的宝物收录：宝物名录、收录数量和累计修正全部归零，名录中的封存记录也会删除。\\n\\n画中世界的人物、人数、修正、军队与冷却保留。', 'Clear [yongle_reset_book.GetName]’s artifact catalogue, count and accumulated artifact effects. Archived catalogue objects are deleted.\\n\\nPainted-world people, counts, effects, troops and cooldown remain.'),
        'yongle_reset_world_confirm': ('确认：清空画中世界。', 'Confirm: Clear the Painted World'),
        'yongle_reset_artifacts_confirm': ('确认：清空宝物收录。', 'Confirm: Clear Artifact Records'),
        'yongle_reset_world_done': ('当前大典的画中世界修正、名录及数量已全部清空。', 'This encyclopedia’s painted-world catalogue, count and effects have been cleared.'),
        'yongle_reset_artifacts_done': ('当前大典的宝物收录修正、名录及数量已全部清空。', 'This encyclopedia’s artifact catalogue, count and effects have been cleared.'),
        'yongle_reset_world_pending': ('正在收回画中军；部队清理核验通过后，才会清空本书画中世界。', 'Recalling the painted host. This book is reset only after troop removal is verified.'),
        'yongle_reset_world_decision': ('【DEBUG】清空画中世界', 'DEBUG: Clear the Painted World'),
        'yongle_reset_artifacts_decision': ('【DEBUG】清空宝物收录', 'DEBUG: Clear Artifact Records'),
        'yongle_reset_world_decision_desc': ('清空当前永乐大典的画中世界修正、人物名录、人数及抽奖次数。有画中军时先收回并核验。选择后进入最终确认。', 'Clear this encyclopedia’s painted-world effects, people, counts and draws. An active host must be recalled and verified first. Opens final confirmation.'),
        'yongle_reset_artifacts_decision_desc': ('清空当前永乐大典的宝物收录修正、宝物名录及收录数量，删除对应封存记录。选择后进入最终确认。', 'Clear this encyclopedia’s recorded artifact effects, catalogue and count, deleting its archived catalogue objects. Opens final confirmation.'),
    }
    for key, (chinese, english) in entries.items():
        zh[key], en[key] = chinese, english
    LAYOUT.insert(-1, ('26｜DEBUG：分别清零大典累计修正', [('决议、类别选择与最终确认', ' '.join(entries))]))

    write('common/scripted_triggers/yongle_reset_triggers.txt', '''
yongle_reset_book_valid_trigger = {
    is_alive = yes
    is_ai = no
    NOT = { yongle_is_archive_keeper_trigger = yes }
    exists = scope:yongle_reset_book
    any_character_artifact = { this = scope:yongle_reset_book has_variable = yongle_is_encyclopedia }
}
yongle_reset_pending_book_valid_trigger = {
    is_alive = yes
    NOT = { yongle_is_archive_keeper_trigger = yes }
    has_variable = yongle_reset_pending_book
    any_character_artifact = { this = root.var:yongle_reset_pending_book has_variable = yongle_is_encyclopedia }
}
''', True)
    effects = 'yongle_reset_world_effect = {\n    yongle_prison_stop_effect = yes\n'
    for cat in CATEGORIES:
        effects += f'    clear_variable_list = yongle_world_people_{cat}\n    clear_variable_list = yongle_world_people_{cat}_sorted\n'
        effects += f'    set_variable = {{ name = yongle_world_count_{cat} value = 0 }}\n'
        if cat in POOLS:
            effects += f'    set_variable = {{ name = yongle_world_draws_{cat} value = 0 }}\n'
            for index in range(len(POOLS[cat])):
                effects += f'    set_variable = {{ name = yongle_world_score_{cat}_{index} value = 0 }}\n'
    effects += '    set_variable = { name = yongle_world_people_count value = 0 }\n'
    for key in ('yongle_world_host_active', 'yongle_world_host_roster_count', 'yongle_world_host_owner', 'yongle_world_ever_raised', 'yongle_world_registry_ready', 'yongle_world_cooldown_days', 'yongle_world_cooldown_until', 'yongle_world_cooldown_due', 'yongle_world_watch_queued'):
        effects += f'    remove_variable = {key}\n'
    effects += '    yongle_world_refresh_modifiers_effect = yes\n}\nyongle_reset_artifacts_effect = {\n'
    for rarity in RARITIES:
        effects += f"""    every_in_list = {{
        variable = yongle_archive_{rarity}
        limit = {{ has_variable = yongle_catalogue_snapshot artifact_owner = {{ yongle_is_archive_keeper_trigger = yes }} }}
        save_scope_as = yongle_reset_entry
        artifact_owner = {{ destroy_owned_artifact = scope:yongle_reset_entry }}
    }}
    clear_variable_list = yongle_archive_{rarity}
"""
    effects += '''    set_variable = { name = yongle_consumed_count value = 0 }
    clear_artifact_modifiers = yes
    yongle_world_refresh_modifiers_effect = yes
}
# Character root. Hold a persistent target through asynchronous host cleanup.
yongle_request_world_reset_effect = {
    if = {
        limit = { yongle_reset_book_valid_trigger = yes NOT = { has_variable = yongle_world_cleanup_pending } }
        scope:yongle_reset_book = { yongle_prison_stop_effect = yes }
        if = {
            limit = { scope:yongle_reset_book = { has_variable = yongle_world_host_active } }
            set_variable = { name = yongle_reset_pending_book value = scope:yongle_reset_book }
            set_variable = { name = yongle_world_cleanup_pending value = 3 }
            yongle_world_begin_cleanup_request_effect = yes
            custom_tooltip = yongle_reset_world_pending
        }
        else = {
            scope:yongle_reset_book = { yongle_reset_world_effect = yes }
            custom_tooltip = yongle_reset_world_done
        }
    }
}
'''
    write('common/scripted_effects/yongle_reset_effects.txt', effects, True)
    decisions = ''
    for number, kind in ((2, 'world'), (3, 'artifacts')):
        decisions += f"""yongle_reset_{kind}_decision = {{
    picture = {{ reference = "gfx/interface/illustrations/decisions/decision_smith.dds" }}
    desc = yongle_reset_{kind}_decision_desc
    selection_tooltip = yongle_reset_{kind}_decision
    confirm_text = yongle_reset_decision_confirm
    is_shown = {{
        is_alive = yes
        is_ai = no
        NOT = {{ yongle_is_archive_keeper_trigger = yes }}
        any_character_artifact = {{ has_variable = yongle_is_encyclopedia }}
    }}
    is_valid = {{ any_character_artifact = {{ has_variable = yongle_is_encyclopedia }} }}
    effect = {{
        hidden_effect = {{
            yongle_find_or_create_effect = yes
            scope:yongle_current = {{ save_scope_as = yongle_reset_book }}
            trigger_event = yongle_reset.{number:04d}
        }}
    }}
    ai_check_interval = 0
}}
"""
    write('common/decisions/yongle_reset_decisions.txt', decisions, True)
    events = 'namespace = yongle_reset\n'
    for number, kind in ((2, 'world'), (3, 'artifacts')):
        action = ('yongle_request_world_reset_effect = yes' if kind == 'world' else 'hidden_effect = { scope:yongle_reset_book = { yongle_reset_artifacts_effect = yes } } custom_tooltip = yongle_reset_artifacts_done')
        availability = ('yongle_reset_book_valid_trigger = yes NOT = { has_variable = yongle_world_cleanup_pending }' if kind == 'world' else 'yongle_reset_book_valid_trigger = yes')
        events += f'''yongle_reset.{number:04d} = {{
    type = character_event
    title = yongle_reset_title
    desc = yongle_reset_{kind}_desc
    theme = learning
    left_portrait = root
    trigger = {{ yongle_reset_book_valid_trigger = yes }}
    option = {{
        name = yongle_reset_{kind}_confirm
        trigger = {{ {availability} }}
        show_as_unavailable = {{ always = yes }}
        if = {{
            limit = {{ {availability} }}
            {action}
        }}
    }}
    option = {{ name = yongle_reset_cancel }}
}}
'''
    write('events/yongle_reset_events.txt', events, True)


def check_ledger_debug(mod, block):
    read = lambda name: (mod / name).read_text(encoding='utf-8-sig')
    effects = read('common/scripted_effects/yongle_reset_effects.txt')
    _, _, world = block(effects, 'yongle_reset_world_effect')
    _, _, artifacts = block(effects, 'yongle_reset_artifacts_effect')
    assert world.count('name = yongle_world_score_') == sum(map(len, POOLS.values()))
    assert world.count('name = yongle_world_draws_') == len(POOLS)
    assert world.count('clear_variable_list = yongle_world_people_') == 2 * len(CATEGORIES)
    assert 'clear_artifact_modifiers' not in world and 'yongle_archive_' not in world
    assert 'yongle_consumed_count' not in world and 'destroy_owned_artifact' not in world
    assert artifacts.count('clear_variable_list = yongle_archive_') == 4
    assert 'name = yongle_consumed_count value = 0' in artifacts
    assert 'has_variable = yongle_catalogue_snapshot' in artifacts
    assert 'yongle_is_archive_keeper_trigger = yes' in artifacts
    assert artifacts.index('clear_artifact_modifiers = yes') < artifacts.index('yongle_world_refresh_modifiers_effect = yes')
    assert 'yongle_world_score_' not in artifacts and 'yongle_world_people_' not in artifacts
    assert 'yongle_world_host_active' not in artifacts and 'yongle_world_cooldown_' not in artifacts
    assert 'destroy_all_event_troops' not in effects and 'random' not in effects
    events = read('events/yongle_reset_events.txt')
    for number in (2, 3):
        _, _, event = block(events, f'yongle_reset.{number:04d}')
        assert event.count('yongle_reset_book_valid_trigger = yes') == 3
        assert 'name = yongle_reset_cancel' in event
    cleanup = read('common/scripted_effects/yongle_host_cleanup.txt')
    _, _, commit = block(cleanup, 'yongle_world_commit_host_cleanup_effect')
    assert 'var:yongle_world_cleanup_pending = 3' in commit
    assert 'var:yongle_reset_pending_book = { yongle_reset_world_effect = yes }' in commit
    assert 'any_character_artifact = { this = scope:yongle_reset_book has_variable = yongle_is_encyclopedia }' in read('common/scripted_triggers/yongle_reset_triggers.txt')
