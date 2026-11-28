"""Reader menu and permanent, non-equippable catalogue snapshots."""
from script_patch import PatchContext

RARITIES = ('common', 'masterwork', 'famed', 'illustrious')


def write_catalogue(write, mod, zh, en):
    _patch_reader_decision(write, mod)
    _write_holder_display(write, zh, en)
    _write_catalogue_ledger(write)
    _patch_artifact_collection(write, mod)
    _write_snapshot_definitions(write)
    _write_catalogue_events(write)
    _patch_reader_menu(write, mod)
    _register_catalogue_text(zh, en)


def _patch_reader_decision(write, mod):
    decisions = mod / 'common/decisions/yongle_decisions.txt'
    write(str(decisions.relative_to(mod)), PatchContext(str(decisions.relative_to(mod)), 'catalogue.patch').replace(decisions.read_text(encoding='utf-8-sig'), 'trigger_event = yongle.0001', 'trigger_event = yongle_catalogue.0001', expected=1), True)


def _write_holder_display(write, zh, en):
    # Native tooltip and artifact detail window share this holder label.
    # Change only its display; the real archival owner remains untouched.
    write('common/customizable_localization/yongle_holder_display.txt', """
yongle_holder_display = {
    type = character
    text = {
        trigger = { yongle_is_archive_keeper_trigger = yes }
        localization_key = yongle_holder_unknown
    }
    text = { localization_key = yongle_holder_normal }
}
""", True)
    zh.update({
        'ARTIFACT_CURRENT_HOLDER': "当前持有者：[Artifact.GetOwner.Custom('yongle_holder_display')]",
        'yongle_holder_unknown': '《永乐大典》',
        'yongle_holder_normal': '[ROOT.Char.GetName]',
    })
    en.update({
        'ARTIFACT_CURRENT_HOLDER': "Current Holder: [Artifact.GetOwner.Custom('yongle_holder_display')]",
        'yongle_holder_unknown': 'Yongle Encyclopedia',
        'yongle_holder_normal': '[ROOT.Char.GetName]',
    })
    # replace/ ensures this one native key wins independently of load ordering.
    for language, label in (('simp_chinese', zh['ARTIFACT_CURRENT_HOLDER']), ('english', en['ARTIFACT_CURRENT_HOLDER'])):
        write(f'localization/{language}/replace/yongle_holder_l_{language}.yml',
              f'l_{language}:\n ARTIFACT_CURRENT_HOLDER:0 "{label}"', True)
    # Keep the native override in replace/ only, without duplicate definitions.
    del zh['ARTIFACT_CURRENT_HOLDER']
    del en['ARTIFACT_CURRENT_HOLDER']


def _write_catalogue_ledger(write):

    # Keep a separate archival owner, so records never enter a player's inventory
    # and cannot contribute a second set of modifiers. Keep the original object
    # to preserve its visuals; make it a read-only archived entry instead.
    effects = '''
yongle_catalogue_record_effect = {
    hidden_effect = {
    clear_saved_scope = yongle_archive_record
    if = {
        limit = { NOT = { exists = global_var:yongle_archive_keeper } }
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
            save_scope_as = yongle_archive_keeper
        }
        scope:yongle_archive_keeper ?= { add_character_flag = yongle_archive_keeper }
        if = {
            limit = { exists = scope:yongle_archive_keeper }
            set_global_variable = { name = yongle_archive_keeper value = scope:yongle_archive_keeper }
        }
    }
    global_var:yongle_archive_keeper ?= {
        scope:yongle_food = {
            # Preserve the original type, visuals, features, name and modifiers.
            # No reforging: native reforge requires a type and may replace visuals.
            set_variable = { name = yongle_catalogue_snapshot value = yes }
            set_variable = { name = artifact_prevent_transfer value = yes }
            set_should_decay = no
            set_variable = { name = suppress_artifact_notifications value = yes }
            set_owner = { target = global_var:yongle_archive_keeper generate_history = no }
            yongle_catalogue_clear_claims_effect = yes
            save_scope_as = yongle_archive_record
        }
    }
    if = {
        limit = { exists = scope:yongle_archive_record }
        scope:yongle_current = {
'''
    for i, rarity in enumerate(RARITIES):
        effects += f'''            {'if' if i == 0 else 'else_if'} = {{
                limit = {{ scope:yongle_food = {{ rarity = {rarity} }} }}
                add_to_variable_list = {{ name = yongle_archive_{rarity} target = scope:yongle_archive_record }}
            }}
'''
    effects += '''        }
    }
    }
}
yongle_catalogue_copy_effect = {
    scope:yongle_form_source = {
'''
    for rarity in RARITIES:
        effects += f'''        every_in_list = {{
            variable = yongle_archive_{rarity}
            save_scope_as = yongle_archive_entry
            scope:yongle_current = {{
                add_to_variable_list = {{ name = yongle_archive_{rarity} target = scope:yongle_archive_entry }}
            }}
        }}
'''
    effects += '    }\n}\n'
    write('common/scripted_effects/yongle_catalogue_effects.txt', effects, True)


def _patch_artifact_collection(write, mod):
    core = mod / 'common/scripted_effects/yongle_effects.txt'
    text = core.read_text(encoding='utf-8-sig')
    text = PatchContext(str(core.relative_to(mod)), 'catalogue.patch').replace(text, '    destroy_owned_artifact = scope:yongle_food', '''    yongle_catalogue_record_effect = yes
    if = {
        limit = { NOT = { exists = scope:yongle_archive_record } }
        destroy_owned_artifact = scope:yongle_food
    }''', expected=1)
    write(str(core.relative_to(mod)), text, True)
    forms = mod / 'common/scripted_effects/yongle_form_effects.txt'
    text = PatchContext(str(forms.relative_to(mod)), 'catalogue.patch').replace(forms.read_text(encoding='utf-8-sig'), '            destroy_owned_artifact = scope:yongle_form_source', '            yongle_catalogue_copy_effect = yes\n            destroy_owned_artifact = scope:yongle_form_source', expected=3)
    write(str(forms.relative_to(mod)), text, True)


def _write_snapshot_definitions(write):
    write('common/artifacts/templates/yongle_catalogue_template.txt', '''
yongle_catalogue_template = {
    can_equip = { custom_description = { text = yongle_catalogue_read_only_tt always = no } }
    can_benefit = { always = yes }
    can_reforge = { always = no }
    can_repair = { always = no }
    fallback = { }
    ai_score = { value = 0 }
}
''', True)
    write('common/traits/yongle_catalogue_traits.txt', '''
yongle_archive_keeper_trait = {
    immortal = yes
    health = 100
    fertility = -1
    can_have_children = no
    inheritance_blocker = all
    claim_inheritance_blocker = all
    disables_combat_leadership = yes
    incapacitating = yes
    shown_in_encyclopedia = no
    shown_in_ruler_designer = no
}
''', True)


def _write_catalogue_events(write):
    events = '''
namespace = yongle_catalogue
yongle_catalogue.0001 = {
    type = character_event
    immediate = { yongle_catalogue_refresh_privacy_effect = yes }
    title = yongle_catalogue_menu_title
    desc = yongle_catalogue_menu_desc
    theme = learning
    left_portrait = root
    option = { name = yongle_catalogue_treasures trigger_event = yongle_catalogue.0002 }
    option = { name = yongle_close }
}
yongle_catalogue.0002 = {
    type = character_event
    title = yongle_catalogue_rarity_title
    desc = yongle_catalogue_rarity_desc
    theme = learning
    left_portrait = root
'''
    for index, rarity in enumerate(RARITIES, 10):
        events += f'    option = {{ name = yongle_catalogue_{rarity} trigger_event = yongle_catalogue.{index:04d} }}\n'
    events += '    option = { name = yongle_catalogue_back trigger_event = yongle_catalogue.0001 }\n}\n'
    for index, rarity in enumerate(RARITIES, 10):
        events += f'''
yongle_catalogue.{index:04d} = {{
    type = character_event
    title = yongle_catalogue_{rarity}_title
    desc = yongle_catalogue_list_desc
    theme = learning
    left_portrait = root
    widget = {{ gui = "yongle_catalogue_{rarity}_view" container = "custom_widgets_container" }}
    option = {{ name = yongle_catalogue_back trigger_event = yongle_catalogue.0002 }}
    option = {{ name = yongle_close }}
}}
'''
        model = f"EventWindowWidget.GetScope.GetRootScope.Char.MakeScope.Var('yongle_display_book').Artifact.MakeScope.GetList('yongle_archive_{rarity}')"
        write(f'gui/event_window_widgets/yongle_catalogue_{rarity}_view.gui', f'''
vbox = {{
    name = "yongle_catalogue_{rarity}_view"
    layoutpolicy_horizontal = expanding
    text_multi = {{
        visible = "[Not(DataModelHasItems({model}))]"
        text = "yongle_catalogue_empty"
        max_width = 440
        autoresize = yes
    }}
    scrollbox = {{
        size = {{ 460 300 }}
        layoutpolicy_horizontal = expanding
        blockoverride "scrollbox_content" {{
            vbox = {{
                layoutpolicy_horizontal = expanding
                spacing = 10
                datamodel = "[{model}]"
                item = {{
                    vbox = {{
                        datacontext = "[Scope.Artifact]"
                        layoutpolicy_horizontal = expanding
                        visible = "[Artifact.IsValid]"
                        text_multi = {{
                            text = "[Artifact.GetName]"
                            max_width = 420
                            autoresize = yes
                        }}
                        text_multi = {{
                            layoutpolicy_horizontal = expanding
                            text = "[Artifact.GetModifierEffects]"
                            max_width = 420
                            autoresize = yes
                        }}
                    }}
                }}
            }}
        }}
    }}
}}
''', True)
    write('events/yongle_catalogue_events.txt', events, True)


def _patch_reader_menu(write, mod):
    # The total modifiers page returns to the cover.
    reader = mod / 'events/yongle_events.txt'
    text = reader.read_text(encoding='utf-8-sig')
    text = PatchContext(str(reader.relative_to(mod)), 'catalogue.patch').replace(text, '    option = { name = yongle_close }', '    option = { name = yongle_world_back_cover trigger_event = yongle_world.0001 }\n    option = { name = yongle_close }', expected=1)
    write(str(reader.relative_to(mod)), text, True)


def _register_catalogue_text(zh, en):
    zh.update({
        'yongle_manage_decision_tooltip': '选择查阅收录修正或宝物名录',
        'yongle_catalogue_menu_title': '永乐大典',
        'yongle_catalogue_menu_desc': '翻开典籍，查阅其中的记载。',
        'yongle_catalogue_modifiers': '总修正',
        'yongle_catalogue_treasures': '查阅宝物名录。',
        'yongle_catalogue_rarity_title': '永乐大典 · 宝物名录',
        'yongle_catalogue_rarity_desc': '要查阅哪一卷？',
        'yongle_catalogue_back': '返回。',
        'yongle_catalogue_list_desc': '此卷记有已入典的宝物。',
        'yongle_catalogue_empty': '此卷尚无记载。',
        'yongle_catalogue_snapshot_name': '[yongle_food.GetNameNoTooltip]',
        'yongle_catalogue_snapshot_desc': r'《永乐大典》中的宝物资料，原物已入典。\n\n[yongle_food.GetDesc]',
        'yongle_archive_keeper_name': '书灵',
        'yongle_catalogue_read_only_tt': '此物已入典，只供查阅。',
        'trait_yongle_archive_keeper_trait': '典籍库',
        'trait_yongle_archive_keeper_trait_desc': '保存《永乐大典》的宝物资料。',
    })
    en.update({
        'yongle_manage_decision_tooltip': 'Choose recorded modifiers or the artifact catalogue',
        'yongle_catalogue_menu_title': 'Yongle Encyclopedia',
        'yongle_catalogue_menu_desc': 'Open the encyclopedia and consult its records.',
        'yongle_catalogue_modifiers': 'Total Modifiers',
        'yongle_catalogue_treasures': 'Read the artifact catalogue.',
        'yongle_catalogue_rarity_title': 'Artifact Catalogue',
        'yongle_catalogue_rarity_desc': 'Which volume would you like to consult?',
        'yongle_catalogue_back': 'Back.',
        'yongle_catalogue_list_desc': 'This volume records artifacts entered into the encyclopedia.',
        'yongle_catalogue_empty': 'This volume has no entries yet.',
        'yongle_catalogue_snapshot_name': '[yongle_food.GetNameNoTooltip]',
        'yongle_catalogue_snapshot_desc': r'An archival record in the Yongle Encyclopedia. The original artifact has been consumed.\n\n[yongle_food.GetDesc]',
        'yongle_archive_keeper_name': 'Book Spirit',
        'yongle_catalogue_read_only_tt': 'This artifact is archived for reference only.',
        'trait_yongle_archive_keeper_trait': 'Archive',
        'trait_yongle_archive_keeper_trait_desc': 'Preserves artifact records for the Yongle Encyclopedia.',
    })
    for rarity, chinese, english in zip(RARITIES, ('普通', '精良', '名作', '卓越'), ('Common', 'Masterwork', 'Famed', 'Illustrious')):
        zh[f'yongle_catalogue_{rarity}'] = f'{chinese}宝物。'
        zh[f'yongle_catalogue_{rarity}_title'] = f'永乐大典 · {chinese}卷'
        en[f'yongle_catalogue_{rarity}'] = f'{english} artifacts.'
        en[f'yongle_catalogue_{rarity}_title'] = f'{english} Volume'



def check_catalogue(mod, block):
    def read(path):
        return (mod / path).read_text(encoding='utf-8-sig')
    core = read('common/scripted_effects/yongle_effects.txt')
    _, _, record = block(core, 'yongle_devour_effect')
    assert record.count('yongle_catalogue_record_effect = yes') == 1
    assert record.index('copy_artifact_modifiers') < record.index('yongle_catalogue_record_effect = yes') < record.index('destroy_owned_artifact = scope:yongle_food')
    archive = read('common/scripted_effects/yongle_catalogue_effects.txt')
    # The optional scope access also avoids looking up a missing keeper during
    # tooltip prediction or if character creation is interrupted.
    owner = archive.split('global_var:yongle_archive_keeper ?= {', 1)[1].split('yongle_catalogue_copy_effect', 1)[0]
    assert 'create_artifact = {' not in archive
    assert 'reforge_artifact =' not in archive
    assert 'visuals =' not in owner and 'type =' not in owner
    assert 'set_owner = { target = global_var:yongle_archive_keeper' in archive
    assert 'create_artifact = {' not in archive[:archive.index('global_var:yongle_archive_keeper ?= {')]
    assert 'location = root.location' in archive
    assert 'hidden_effect = {' in archive
    assert 'add_gold' not in archive and 'destroy_owned_artifact' not in archive
    template = read('common/artifacts/templates/yongle_catalogue_template.txt')
    for ability in ('can_reforge', 'can_repair'):
        assert f'{ability} = {{ always = no }}' in template
    assert 'can_benefit = { always = yes }' in template
    assert 'text = yongle_catalogue_read_only_tt always = no' in template
    assert 'fallback = { }' in template
    keeper_trait = read('common/traits/yongle_catalogue_traits.txt')
    assert 'immortal = yes' in keeper_trait
    assert 'trait = immortal\n' not in archive  # Native immortal opposes incapable.
    forms = read('common/scripted_effects/yongle_form_effects.txt')
    assert forms.count('yongle_catalogue_copy_effect = yes') == 3
    for form in ('court', 'personal', 'estate'):
        _, _, conversion = block(forms, f'yongle_to_{form}_effect')
        assert conversion.index('yongle_catalogue_copy_effect = yes') < conversion.index('destroy_owned_artifact = scope:yongle_form_source')
    events = read('events/yongle_catalogue_events.txt')
    _, _, menu = block(events, 'yongle_catalogue.0001')
    assert menu.count('option = {') == 3
    assert 'trigger_event = yongle.0001' not in menu
    _, _, cover = block(read('events/yongle_world_events.txt'), 'yongle_world.0001')
    assert 'name = yongle_catalogue_modifiers trigger_event = yongle.0001' in cover
    _, _, totals = block(read('events/yongle_events.txt'), 'yongle.0001')
    assert 'name = yongle_world_back_cover trigger_event = yongle_world.0001' in totals
    assert 'trigger_event = yongle_catalogue.0002' in menu
    _, _, management = block(read('common/decisions/yongle_decisions.txt'), 'yongle_manage_decision')
    assert 'trigger_event = yongle_world.0001' in management
    for rank, rarity in enumerate(RARITIES, 10):
        assert f'rarity = {rarity}' in owner
        assert f'name = yongle_archive_{rarity} target = scope:yongle_archive_record' in archive
        assert f'variable = yongle_archive_{rarity}' in archive
        assert f'name = yongle_archive_{rarity} target = scope:yongle_archive_entry' in archive
        _, _, volume = block(events, f'yongle_catalogue.{rank:04d}')
        assert f'gui = "yongle_catalogue_{rarity}_view"' in volume
        widget = read(f'gui/event_window_widgets/yongle_catalogue_{rarity}_view.gui')
        assert f"GetList('yongle_archive_{rarity}')" in widget
        assert '[Artifact.GetName]' in widget and '[Artifact.GetModifierEffects]' in widget
        assert 'datacontext = "[Scope.Artifact]"' in widget
    # All entry paths finish through the same effect; failed challenges never
    # create a snapshot and opening the catalogue never creates one either.
    assert 'yongle_catalogue_record_effect' not in events
    research = read('common/scripted_effects/yongle_research_effects.txt')
    _, _, finish = block(research, 'yongle_finish_record_effect')
    assert finish.count('yongle_devour_effect = yes') == 1
