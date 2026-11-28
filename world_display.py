"""Native, unscaled display: fixed personal templates and one cached total view."""
from script_patch import PatchContext

from world_rules import POOLS

CACHE = 'yongle_world_display_cache'


def write_world_display(write, mod, zh, en):
    # Unlike GetEffectsDesc, Artifact.GetModifierEffects does not append an
    # unscaled base row. This object is a derived view, never the player's book.
    text = '''yongle_world_prepare_total_display_effect = {
    if = {
        limit = {
            is_ai = no
            NOT = { yongle_is_archive_keeper_trigger = yes }
            exists = scope:yongle_world_book
            any_character_artifact = { this = scope:yongle_world_book has_variable = yongle_is_encyclopedia }
        }
        if = {
            limit = { NOT = { exists = global_var:yongle_archive_keeper } }
            clear_saved_scope = yongle_display_keeper
            create_character = {
                name = yongle_archive_keeper_name
                age = 30
                gender = male
                culture = root.culture
                faith = root.faith
                location = root.location
                random_traits = no
                trait = yongle_archive_keeper_trait
                trait = physique_good_3
                trait = incapable
                trait = celibate
                save_scope_as = yongle_display_keeper
            }
            scope:yongle_display_keeper ?= {
                add_character_flag = yongle_archive_keeper
                set_global_variable = { name = yongle_archive_keeper value = this }
            }
        }
        clear_saved_scope = yongle_world_total_view
        scope:yongle_world_book = {
            if = {
                limit = {
                    exists = var:yongle_world_display_cache
                    var:yongle_world_display_cache = { has_variable = yongle_world_display_only }
                }
                var:yongle_world_display_cache = { save_scope_as = yongle_world_total_view }
            }
        }
        if = {
            limit = { NOT = { exists = scope:yongle_world_total_view } exists = global_var:yongle_archive_keeper }
            global_var:yongle_archive_keeper = {
                create_artifact = {
                    name = yongle_world_effects_title
                    description = yongle_world_empty_line
                    type = yongle_court_book
                    visuals = yongle_visuals
                    rarity = common
                    modifier = yongle_empty_modifier
                    wealth = 1
                    quality = 1
                    template = general_unique_template
                    save_scope_as = yongle_world_total_view
                }
            }
            scope:yongle_world_total_view ?= {
                set_variable = { name = yongle_world_display_only value = 1 }
                # Existing keeper handover and claim isolation transfer these
                # stored objects, but it is never added to any catalogue list.
                set_variable = { name = yongle_catalogue_snapshot value = yes }
                set_variable = { name = artifact_prevent_transfer value = yes }
                set_variable = { name = suppress_artifact_notifications value = yes }
                set_should_decay = no
                yongle_catalogue_clear_claims_effect = yes
            }
            if = {
                limit = { exists = scope:yongle_world_total_view }
                scope:yongle_world_book = { set_variable = { name = yongle_world_display_cache value = scope:yongle_world_total_view } }
            }
        }
        scope:yongle_world_total_view ?= {
            if = {
                limit = {
                    has_variable = yongle_world_display_only
                    NOT = { has_variable = yongle_is_encyclopedia }
                    artifact_owner = { yongle_is_archive_keeper_trigger = yes }
                }
                if = { limit = { is_equipped = yes } unequip_artifact_from_owner = yes }
                clear_artifact_modifiers = yes
                remove_variable = yongle_world_host_active
'''
    for cat, rewards in POOLS.items():
        for i in range(len(rewards)):
            key = f'yongle_world_score_{cat}_{i}'
            text += f'''                if = {{
                    limit = {{ scope:yongle_world_book = {{ has_variable = {key} }} }}
                    set_variable = {{ name = {key} value = scope:yongle_world_book.var:{key} }}
                }}
                else = {{ set_variable = {{ name = {key} value = 0 }} }}
'''
    text += '''                # Rebuild only this unowned-by-player display cache.
                # Show recorded contributions even while the real host is out.
                yongle_world_refresh_modifiers_effect = yes
            }
        }
    }
}
'''
    write('common/scripted_effects/yongle_world_display_effects.txt', text, True)
    write('gui/event_window_widgets/yongle_world_effects_view.gui', '''vbox = {
    name = "yongle_world_effects_view"
    datacontext = "[EventWindowWidget.GetScope.GetRootScope.Char.MakeScope.Var('yongle_display_book').Artifact.MakeScope.Var('yongle_world_display_cache').Artifact]"
    layoutpolicy_horizontal = expanding
    scrollbox = {
        size = { 460 330 }
        layoutpolicy_horizontal = expanding
        blockoverride "scrollbox_content" {
            vbox = {
                layoutpolicy_horizontal = expanding
                margin = { 8 5 }
                text_multi = {
                    visible = "[Artifact.IsValid]"
                    layoutpolicy_horizontal = expanding
                    max_width = 420
                    autoresize = yes
                    align = left
                    text = "[Artifact.GetModifierEffects]"
                }
            }
        }
    }
}
''', True)
    for loc in (zh, en):
        loc['yongle_world_effects_desc'] = PatchContext('localization: yongle_world_effects_desc', 'world_display.patch').replace(loc['yongle_world_effects_desc'], r'\n\n$yongle_world_precision_note$', '', expected=1)


def check_world_display(mod, block):
    from localization_safety import parse_mod_language
    from decimal import Decimal
    from script_blocks import blocks
    from world_rules import CATEGORIES, notification_reward_units
    read = lambda p: (mod / p).read_text(encoding='utf-8-sig')
    display = read('common/scripted_effects/yongle_world_display_effects.txt')
    assert display.count('create_artifact = {') == 1
    assert display.count('clear_artifact_modifiers = yes') == 1
    assert 'copy_artifact_modifiers' not in display
    assert 'add_character_modifier' not in display
    assert 'yongle_world_prepare_book_effect' not in display
    assert 'yongle_world_draw_' not in display and 'random' not in display.replace('random_traits = no', '')
    assert 'NOT = { yongle_is_archive_keeper_trigger = yes }' in display
    assert 'artifact_owner = { yongle_is_archive_keeper_trigger = yes }' in display
    assert 'NOT = { has_variable = yongle_is_encyclopedia }' in display
    assert 'name = yongle_catalogue_snapshot value = yes' in display
    assert 'name = yongle_world_display_only value = 1' in display
    assert display.index('if = { limit = { is_equipped = yes } unequip_artifact_from_owner = yes }') < display.index('clear_artifact_modifiers = yes')
    assert 'add_to_variable_list' not in display  # No catalogue/count entry.

    def descendants(text):
        for name, _, a, b in blocks(text):
            body = text[a + 1:b - 1]
            yield name, body
            yield from descendants(body)

    # The shared source scanner understands '=' blocks; normalize optional
    # scope operators only for this structural inspection, never in game code.
    scopes = list(descendants(display.replace('?=', '=')))
    assert any(n == 'global_var:yongle_archive_keeper' and 'create_artifact = {' in body for n, body in scopes)
    real_book_bodies = [body for n, body in scopes if n == 'scope:yongle_world_book']
    assert real_book_bodies
    assert all('name = yongle_world_score_' not in body for body in real_book_bodies)
    cleared = [body for n, body in scopes if n == 'scope:yongle_world_total_view' and 'clear_artifact_modifiers = yes' in body]
    assert len(cleared) == 1 and 'has_variable = yongle_world_display_only' in cleared[0]
    assert 'yongle_world_refresh_modifiers_effect = yes' in cleared[0]
    for cat, rewards in POOLS.items():
        for i, reward in enumerate(rewards):
            key = f'yongle_world_score_{cat}_{i}'
            assert display.count(f'name = {key} value = scope:yongle_world_book.var:{key}') == 1
            assert any(n == 'if' and
                       f'limit = {{ scope:yongle_world_book = {{ has_variable = {key} }} }}' in body
                       and f'name = {key} value = scope:yongle_world_book.var:{key}' in body
                       and len([1 for child, *_ in blocks(body) if child == 'set_variable']) == 1
                       for n, body in scopes)
    assert display.count('value = scope:yongle_world_book.var:yongle_world_score_') == sum(map(len, POOLS.values()))
    world = read('common/scripted_effects/yongle_world_effects.txt')
    _, _, copy = block(world, 'yongle_world_copy_book_effect')
    assert 'scope:yongle_form_source.var:yongle_world_display_cache' in copy
    _, _, event = block(read('events/yongle_world_events.txt'), 'yongle_world.0003')
    assert 'yongle_world_prepare_total_display_effect = yes' in event
    assert event.index('save_scope_as = yongle_world_book') < event.index('yongle_world_prepare_total_display_effect = yes')
    summary = read('gui/event_window_widgets/yongle_world_effects_view.gui')
    assert summary.count('[Artifact.GetModifierEffects]') == 1
    assert 'yongle_world_display_cache' in summary and 'GetEffectsDesc' not in summary
    assert 'DataModelFirst' not in summary and 'max_height' not in summary
    custom = read('common/customizable_localization/yongle_world_loc.txt')
    notification = read('common/modifiers/yongle_world_notification_modifiers.txt')
    localization = parse_mod_language(mod, 'simp_chinese')
    for cat in CATEGORIES:
        gui = read(f'gui/event_window_widgets/yongle_world_people_{cat}_view.gui')
        assert 'portrait_head_small' in gui
        assert 'GetEffectsDesc' not in gui and 'DataModelFirst' not in gui and 'max_height' not in gui
        assert 'yongle_world_score_' not in gui
        for i, reward in enumerate(POOLS.get(cat, [])):
            slot = f'{cat}_{i}'
            assert f"Character.Custom('yongle_world_person_effect_{slot}')" in gui
            _, _, person_selector = block(custom, 'yongle_world_person_effect_' + slot)
            assert person_selector.count('yongle_world_reward_' + slot + '_recorded = ') == len(notification_reward_units(reward))
            for units in notification_reward_units(reward):
                key = f'yongle_world_person_effect_{slot}_{units}'
                expected = f"[GetModifier('yongle_world_notification_{slot}_{units}').GetDescWithBulletPointEffects]"
                assert localization[key] == expected, key
            _, _, native_selector = block(custom, 'yongle_world_feed_' + slot)
            assert native_selector.count('yongle_world_reward_' + slot + '_recorded = ') == len(notification_reward_units(reward))
            for units in notification_reward_units(reward):
                _, _, native_value = block(notification, f'yongle_world_notification_{slot}_{units}')
                assert 'scale' not in native_value
                expected = Decimal('0.02' if reward.points else '0.0002') * units * reward.sign
                assert f'{reward.field} = {expected:f}' in native_value
    assert not (mod / 'gui/frontend_main.gui').exists()
    assert not any('yongle_world_return_value_probe' in p.read_text(encoding='utf-8-sig')
                   for p in (mod / 'gui').rglob('*.gui'))
    return {'personal_native_selectors': sum(map(len, POOLS.values())), 'copied_total_fields': sum(map(len, POOLS.values())),
            'menu_probe': 'absent', 'player_artifact_modification': 'none'}
