"""Build the mod only through main(); imports never generate or package files."""
from dataclasses import dataclass, field
from pathlib import Path
import json
import re
import zipfile

from build_pipeline import Stage, run_pipeline
from native_inputs import NativeInputRecorder
from release_metadata import load_release_metadata, render_descriptor, check_release_metadata
from script_blocks import first_block as block
from script_patch import PatchContext

ROOT = Path(__file__).resolve().parent
GAME = Path('E:/Steam/steamapps/common/Crusader Kings III/game')


@dataclass
class BuildContext:
    root: Path
    game: Path
    metadata: dict = field(default_factory=dict)
    vanilla: str = ''
    interaction: str = ''
    allowed: str = ''
    zh: dict = field(default_factory=dict)
    en: dict = field(default_factory=dict)
    world_previous_keys: set = field(default_factory=set)
    world_metadata: dict = field(default_factory=dict)
    isolation_manifest: dict = field(default_factory=dict)
    decision_storage_metadata: object = None
    completed_stages: tuple = ()
    produced_files: set = field(default_factory=set)
    native_inputs: NativeInputRecorder | None = None

    @property
    def mod(self):
        return self.root / 'yongle_dadian'

    @property
    def version(self):
        return self.metadata['version']

    def write(self, path, text, bom=False):
        target = self.mod / path
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(text, bytes):
            target.write_bytes(text)
        else:
            target.write_text(text.strip() + '\n', encoding='utf-8-sig' if bom else 'utf-8')
        self.produced_files.add(target.relative_to(self.mod).as_posix())


def prepare(context):
    context.metadata = load_release_metadata(context.root)


def generate_base(context):
    context.vanilla, context.interaction = _write_destroy_interaction(context.write, context.mod, context.game)
    context.write('descriptor.mod', render_descriptor(context.metadata))
    _write_base_artifact(context.write)
    context.allowed = _write_base_decisions(context.write)
    _write_base_reader(context.write)
    context.zh, context.en = _base_localization()


def _write_destroy_interaction(write, mod, game):
    # Override only the named interaction, preserving the current vanilla AI logic,
    # mission-item guards, coronation guards and ordinary destruction rewards.
    vanilla = (game / 'common/character_interactions/00_artifact_interactions.txt').read_text(encoding='utf-8-sig')
    a, b, _ = block(vanilla, 'destroy_artifact_interaction')
    interaction = vanilla[a:b].strip()
    a, b, old = block(interaction, 'has_valid_target_showing_failures_only')
    interaction = interaction[:a] + '''
    has_valid_target_showing_failures_only = {
        trigger_if = {
            limit = { NOT = { scope:yongle_feed_selected = yes } }
''' + old + '''
        }
        trigger_if = {
            limit = { scope:yongle_feed_selected = yes }
            scope:actor = {
                is_ai = no
                yongle_ready_trigger = yes
            }
            scope:target = {
                NOT = { has_variable = yongle_is_encyclopedia }
            }
        }
    }''' + interaction[b:]
    a, b, old = block(interaction, 'can_be_picked_artifact')
    interaction = interaction[:a] + '\n    can_be_picked_artifact = {\n        scope:target = { NOT = { has_variable = yongle_is_encyclopedia } }\n' + old + '\n    }' + interaction[b:]
    a, b, old = block(interaction, 'on_accept')
    interaction = interaction[:a] + '''
    options_heading = yongle_destroy_heading
    send_options_exclusive = yes
    send_option = {
        flag = yongle_normal_destroy
        localization = yongle_normal_destroy
        current_description = yongle_normal_destroy_desc
        is_shown = { always = yes }
        is_valid = { always = yes }
        starts_enabled = { always = yes }
    }
    send_option = {
        flag = yongle_feed_selected
        localization = yongle_feed_selected
        current_description = yongle_feed_selected_desc
        is_shown = {
            scope:actor = {
                is_ai = no
                any_character_artifact = { has_variable = yongle_is_encyclopedia }
            }
        }
        is_valid = {
            scope:actor = { yongle_ready_trigger = yes }
            trigger_if = {
                limit = { exists = scope:target }
                scope:target = {
                    NOT = { has_variable = yongle_is_encyclopedia }
                }
            }
            trigger_else = { always = no }
        }
        starts_enabled = { always = no }
    }
    on_accept = {
        if = {
            limit = { scope:yongle_feed_selected = yes }
            scope:target = { save_scope_as = yongle_food }
            scope:actor = { yongle_begin_research_effect = yes }
        }
        else {
''' + old + '''
        }
    }''' + interaction[b:]
    # Jomini requires else = { ... }.
    interaction = PatchContext('common/character_interactions/zzzzzz_yongle_destroy_interaction.txt', 'build.build').replace(interaction, '        else {', '        else = {', expected=1)
    obsolete = mod / 'common/character_interactions/zz_yongle_destroy_interaction.txt'
    if obsolete.exists(): obsolete.unlink()
    write('common/character_interactions/zzzzzz_yongle_destroy_interaction.txt', '# Vanilla destruction interaction plus encyclopedia collection; no third-party dependencies.\n' + interaction, True)
    feed_marker = interaction.index('flag = yongle_feed_selected')
    _, _, feed_valid = block(interaction[feed_marker:], 'is_valid')
    _, _, target_guard = block(feed_valid, 'trigger_if')
    assert target_guard.index('exists = scope:target') < target_guard.index('scope:target = {')
    assert 'trigger_else = { always = no }' in feed_valid
    assert 'NOT = { has_variable = yongle_is_encyclopedia }' in target_guard


    # The native window already renders its options, including self interactions.
    # Remove the obsolete injected panel instead of shadowing the whole native GUI.
    obsolete_confirmation = mod / 'gui/interaction_confirmation.gui'
    if obsolete_confirmation.exists():
        obsolete_confirmation.unlink()
    return vanilla, interaction


def _write_base_artifact(write):
    write('common/scripted_effects/yongle_effects.txt', '''
# Character scope. Finds an owned idol or creates an empty one, without equipping.
yongle_find_or_create_effect = {
    if = {
        limit = { NOT = { any_character_artifact = { has_variable = yongle_is_encyclopedia } } }
        create_artifact = {
            name = yongle_name
            description = yongle_desc
            type = yongle_court_book
            visuals = yongle_visuals
            rarity = illustrious
            modifier = yongle_empty_modifier
            wealth = 100
            quality = 100
            template = general_unique_template
            save_scope_as = yongle_current
        }
        scope:yongle_current = {
            set_variable = { name = yongle_is_encyclopedia value = yes }
            set_variable = { name = yongle_book_version value = 2 }
            set_variable = { name = yongle_consumed_count value = 0 }
            set_variable = { name = artifact_prevent_transfer value = yes }
            set_should_decay = no
        }
    }
    else = {
        random_character_artifact = {
            limit = { has_variable = yongle_is_encyclopedia }
            save_scope_as = yongle_current
        }
    }
    scope:yongle_current ?= {
        set_artifact_name = yongle_name
        set_artifact_description = yongle_desc
    }
    # The GUI reads this saved artifact reference; refreshed whenever opened.
    if = {
        limit = { exists = scope:yongle_current }
        set_variable = { name = yongle_display_book value = scope:yongle_current }
    }
}

# Character scope; source artifact has already been selected by the interaction.
yongle_devour_effect = {
    yongle_find_or_create_effect = yes
    scope:yongle_current = {
        copy_artifact_modifiers = scope:yongle_food
        change_variable = { name = yongle_consumed_count add = 1 }
    }
    # Copy first, destroy second. Never grants vanilla destruction gold/piety.
    destroy_owned_artifact = scope:yongle_food
    send_interface_toast = {
        type = event_toast_effect_neutral
        title = yongle_fed_title
        left_icon = root
        custom_tooltip = yongle_fed_desc
    }
}
''', True)

    write('common/modifiers/yongle_modifiers.txt', 'yongle_empty_modifier = { prowess = 0 }', True)
    write('common/artifacts/visuals/yongle_visuals.txt', '''
# Vanilla placeholder art; does not require a generated texture or DLC model.
yongle_visuals = {
    icon = "tgp_chinese_book_01.dds"
    support_type = "lectern"
    asset = tgp_chinese_book_01_a_entity
}
''', True)


def _write_base_decisions(write):
    # An independent decision avoids the vanilla rarity gate on opening Destroy.
    allowed = '''is_equipped = no
NOT = { has_variable = yongle_catalogue_snapshot }
NOT = { has_variable = yongle_is_encyclopedia }
NOT = { has_variable = 1025_treasure_map }
NOT = { has_variable = is_tribute_mission_artifact }
NOT = { has_variable = mandala_capital_05_unconfirmed_talisman }
'''
    write('common/decisions/yongle_feed_decision.txt', '''
yongle_feed_decision = {
    picture = { reference = "gfx/interface/illustrations/decisions/decision_smith.dds" }
    desc = yongle_feed_decision_desc
    selection_tooltip = yongle_feed_decision_tooltip
    confirm_text = yongle_feed_decision_confirm
    is_shown = {
        is_ai = no
        is_alive = yes
        any_character_artifact = { has_variable = yongle_is_encyclopedia }
    }
    is_valid = { has_any_artifact = yes yongle_ready_trigger = yes }
    widget = {
        gui = "decision_view_widget_select_artifact"
        controller = select_scope_object
        setup_items = {
            scope:actor = {
                every_character_artifact = {
                    limit = { ''' + allowed + ''' }
                    add_to_list = item_list
                }
            }
        }
        default_item = {
            scope:actor = {
                random_character_artifact = {
                    limit = { ''' + allowed + ''' }
                    save_scope_as = selected_item
                }
            }
        }
        is_item_valid = { ''' + allowed + ''' }
        # Also used by the engine when determining default/available choices.
        ai_item_will_do = { value = 10 }
    }
    effect = {
        if = {
            limit = { exists = scope:selected_item }
            scope:selected_item = { save_scope_as = yongle_food }
            hidden_effect = { yongle_begin_research_effect = yes }
            custom_tooltip = yongle_request_desc
        }
    }
    ai_check_interval = 0
}
''', True)
    write('common/decisions/yongle_decisions.txt', '''
yongle_obtain_decision = {
    picture = { reference = "gfx/interface/illustrations/decisions/decision_smith.dds" }
    desc = yongle_obtain_decision_desc
    selection_tooltip = yongle_obtain_decision_tooltip
    confirm_text = yongle_obtain_decision_confirm
    is_shown = {
        is_ai = no
        is_alive = yes
        NOT = { any_character_artifact = { has_variable = yongle_is_encyclopedia } }
    }
    is_valid = { always = yes }
    effect = {
        hidden_effect = { yongle_find_or_create_effect = yes }
        custom_tooltip = yongle_obtained_tt
        hidden_effect = { trigger_event = { id = yongle.0002 days = 1 } }
    }
    ai_check_interval = 0
}

yongle_manage_decision = {
    picture = { reference = "gfx/interface/illustrations/decisions/decision_smith.dds" }
    desc = yongle_manage_decision_desc
    selection_tooltip = yongle_manage_decision_tooltip
    confirm_text = yongle_manage_decision_confirm
    is_shown = {
        is_ai = no
        is_alive = yes
        any_character_artifact = { has_variable = yongle_is_encyclopedia }
    }
    is_valid = { always = yes }
    effect = {
        custom_tooltip = yongle_manage_decision_tooltip
        if = {
            limit = { any_character_artifact = { has_variable = yongle_is_encyclopedia } }
            hidden_effect = { yongle_find_or_create_effect = yes }
            trigger_event = yongle.0001
        }
    }
    ai_check_interval = 0
}
''', True)
    return allowed


def _write_base_reader(write):
    write('events/yongle_events.txt', '''
namespace = yongle
yongle.0002 = {
    type = character_event
    title = yongle.0002.t
    desc = yongle.0002.desc
    theme = learning
    left_portrait = root
    option = { name = yongle.0002.a }
}
yongle.0001 = {
    type = character_event
    title = yongle.0001.t
    desc = yongle.0001.desc
    theme = stewardship
    left_portrait = root
    widget = {
        gui = "yongle_modifier_view"
        container = "custom_widgets_container"
    }
    option = { name = yongle_close }
}
''', True)
    write('gui/event_window_widgets/yongle_modifier_view.gui', '''
vbox = {
    name = "yongle_modifier_view"
    layoutpolicy_horizontal = expanding
    datacontext = "[EventWindowWidget.GetScope.GetRootScope.Char.MakeScope.Var('yongle_display_book').Artifact]"
    visible = "[Artifact.IsValid]"
    spacing = 8
    text_multi = {
        layoutpolicy_horizontal = expanding
        max_width = 440
        text = "yongle_view_count"
        autoresize = yes
    }
    scrollbox = {
        name = "yongle_scrollable_modifiers"
        size = { 460 300 }
        layoutpolicy_horizontal = expanding
        blockoverride "scrollbox_content" {
            vbox = {
                layoutpolicy_horizontal = expanding
                margin = { 8 5 }
                text_multi = {
                    layoutpolicy_horizontal = expanding
                    max_width = 420
                    autoresize = yes
                    text = "[Artifact.GetModifierEffects]"
                }
            }
        }
    }
}
''', True)


def _base_localization():
    zh = {
     'yongle_name':'永乐大典',
     'yongle_desc':'汇聚万宝精粹的旷世巨典。收录宝物时，原物化为书中篇章，其全部属性修正永久存于典籍。置于宫廷书籍展示槽后生效。',
     'yongle_empty_modifier':'尚未收录',
     'yongle_feed_decision':'永乐大典：收录宝物',
     'yongle_feed_decision_desc':'选择一件未装备或未展示的宝物，将它销毁并把全部属性修正永久收录进《永乐大典》，包括负面修正。不获得普通拆毁的金钱或虔诚收益。',
     'yongle_feed_decision_tooltip':'选择一件宝物，将其属性永久收录入典',
     'yongle_feed_decision_confirm':'确认销毁并收录',
     'yongle_destroy_heading':'如何处理这件宝物',
     'yongle_normal_destroy':'普通拆毁',
     'yongle_normal_destroy_desc':'按原版规则拆毁，获得普通拆毁收益。不会收录属性。',
     'yongle_feed_selected':'收录进《永乐大典》',
     'yongle_feed_selected_desc':'永久销毁所选宝物，将其全部属性修正累加至《永乐大典》，包括负面修正。须满足宝物使用要求；不获得拆毁收益，无法撤销。',
     'yongle_obtain_decision':'获得永乐大典',
     'yongle_obtain_decision_desc':'取得一部尚未收录宝物的《永乐大典》。获得后，此决议会消失，并显示翻看典籍与收录宝物的入口。请手动将典籍放入宫廷书籍展示槽。',
     'yongle_obtain_decision_tooltip':'获得一部空的永乐大典',
     'yongle_obtain_decision_confirm':'获得永乐大典',
     'yongle_obtained_tt':'你获得了《永乐大典》，现在可以翻看和收录宝物。',
     'yongle.0002.t':'永乐大典 · 初成',
     'yongle.0002.desc':'书吏将新装订的《永乐大典》呈到案前。翻开书页，纸墨俱新，只等逐篇编录。',
     'yongle.0002.a':'收下典籍。',
     'yongle_manage_decision':'翻看永乐大典',
     'yongle_manage_decision_desc':'翻开《永乐大典》，查阅人物、宝物名录与累计修正。',
     'yongle_manage_decision_tooltip':'在事件窗口的滚动列表中查看全部收录修正',
     'yongle_manage_decision_confirm':'翻开永乐大典',
     'yongle.0001.t':'永乐大典 · 万宝总目',
     'yongle.0001.desc':r'以下列出《永乐大典》已收录的属性修正，可在列表内滚动查看。将其置于宫廷书籍展示槽后生效；威望与奉献等级相关修正仍由游戏动态结算。\n\n收录只转移属性修正，不转移原物的专属决议、互动、外观和宣称。',
     'yongle_view_count':r"[Artifact.GetName]\n位置：宝物栏左下角“朝廷” → 宫廷书籍\n已收录宝物：[Artifact.MakeScope.Var('yongle_consumed_count').GetValue|0] 件\n#weak 在下方区域内滚动查看全部修正。#!",
     'yongle_close':'合上典籍',
     'yongle_fed_title':'万宝入典',
     'yongle_fed_desc':'原宝物已销毁，修正永久收录进《永乐大典》。可通过决议查阅；典籍需在宫廷书籍槽展示后生效。',
    }
    en = {
     'yongle_name':'Yongle Encyclopedia',
     'yongle_desc':'A monumental encyclopedia preserving the essence of artifacts. Destroy artifacts to permanently record all their modifiers. Display in a royal court book slot to benefit.',
     'yongle_empty_modifier':'Unwritten Pages',
     'yongle_feed_decision':'Yongle Encyclopedia: Record an Artifact',
     'yongle_feed_decision_desc':'Select an unequipped or undisplayed artifact. Irreversibly destroy it and record all its modifiers, including penalties. No ordinary destruction gold or piety reward.',
     'yongle_feed_decision_tooltip':'Choose an artifact to record permanently',
     'yongle_feed_decision_confirm':'Confirm Destruction and Recording',
     'yongle_destroy_heading':'Choose how to dispose of this artifact',
     'yongle_normal_destroy':'Ordinary destruction',
     'yongle_normal_destroy_desc':'Destroy under vanilla rules for the usual rewards, without recording modifiers.',
     'yongle_feed_selected':'Record in the Yongle Encyclopedia',
     'yongle_feed_selected_desc':'Irreversibly destroy this artifact and record all its modifiers, including penalties. You must meet its benefit requirements. No ordinary destruction reward.',
     'yongle_obtain_decision':'Obtain the Yongle Encyclopedia',
     'yongle_obtain_decision_desc':'Obtain an empty encyclopedia. This decision disappears once you own it, revealing the reading and recording decisions. Display the book manually in a royal court book slot.',
     'yongle_obtain_decision_tooltip':'Obtain an empty Yongle Encyclopedia',
     'yongle_obtain_decision_confirm':'Obtain the Encyclopedia',
     'yongle_obtained_tt':'You receive the Yongle Encyclopedia. Reading and recording decisions are now available.',
     'yongle.0002.t':'Yongle Encyclopedia: A New Volume',
     'yongle.0002.desc':'The clerks present the newly bound Yongle Encyclopedia. Its fresh pages await the first entries.',
     'yongle.0002.a':'Accept the volume.',
     'yongle_manage_decision':'Read the Yongle Encyclopedia',
     'yongle_manage_decision_desc':'Read the recorded people, artifacts and cumulative effects in your encyclopedia.',
     'yongle_manage_decision_tooltip':'Read all recorded modifiers in a scrollable event panel',
     'yongle_manage_decision_confirm':'Open the Encyclopedia',
     'yongle.0001.t':'Yongle Encyclopedia: Catalogue of Treasures',
     'yongle.0001.desc':'The modifiers recorded in the Encyclopedia are listed here.',
     'yongle_view_count':r"[Artifact.GetName]\nLocation: Inventory → Court Artifacts → Books\nArtifacts recorded: [Artifact.MakeScope.Var('yongle_consumed_count').GetValue|0]\n#weak Scroll inside the area below to see all modifiers.#!",
     'yongle_close':'Close the Book',
     'yongle_fed_title':'A New Entry in the Encyclopedia',
     'yongle_fed_desc':'The artifact is gone; its modifiers are recorded permanently. Display the encyclopedia in a royal court book slot to benefit.',
    }
    return zh, en


def generate_features(context):
    MOD, GAME = context.mod, context.game
    write = context.write
    zh, en, allowed = context.zh, context.en, context.allowed
    from research import write_research_module
    write_research_module(write, zh, en, allowed)
    from debug_tools import write_debug_module
    write_debug_module(write, zh, en)
    from artifact_forms import write_artifact_forms
    write_artifact_forms(write, zh, en)
    from automatic_compilation import write_automatic_module
    write_automatic_module(write, MOD, zh, en, allowed)
    from catalogue import write_catalogue
    write_catalogue(write, MOD, zh, en)
    from military_studies import write_military_studies
    write_military_studies(write, MOD, GAME, zh, en)
    from notifications import write_notifications
    write_notifications(write, MOD, zh, en)
    from selection_ui import write_selection_ui
    write_selection_ui(write, MOD, GAME)
    world_previous_keys = set(zh)
    from world_build import write_world
    world_metadata = write_world(write, MOD, GAME, zh, en)
    from world_display import write_world_display
    write_world_display(write, MOD, zh, en)
    from ledger_debug import write_ledger_debug
    write_ledger_debug(write, zh, en)
    from world_army import write_world_army
    write_world_army(write, zh, en)
    from world_host_registry import write_host_registry
    write_host_registry(write, MOD, GAME, zh, en)
    from prisoner_automation import write_prisoner_automation
    write_prisoner_automation(write, MOD, zh, en)
    from painted_knights import write_painted_knights
    write_painted_knights(write, MOD, GAME, world_metadata['traits'], zh, en)
    from persuasion import write_persuasion
    write_persuasion(write, MOD, zh, en)
    context.world_previous_keys = world_previous_keys
    context.world_metadata = world_metadata


def apply_isolation(context):
    ROOT, MOD, GAME = context.root, context.mod, context.game
    write = context.write
    zh, en = context.zh, context.en
    from keeper_isolation import write_keeper_isolation
    keeper_isolation = write_keeper_isolation(write, MOD, GAME)
    from knight_isolation import write_knight_isolation
    write_knight_isolation(write, ROOT, MOD, GAME, keeper_isolation, zh, en)
    from knight_identity import write_knight_identity
    write_knight_identity(write, ROOT, MOD, zh, en)
    from keeper_lifecycle import write_keeper_lifecycle
    write_keeper_lifecycle(write)
    from decision_storage import write_decision_storage
    decision_storage_metadata = write_decision_storage(write, MOD, zh, en)
    context.isolation_manifest = keeper_isolation
    context.decision_storage_metadata = decision_storage_metadata


def write_localization(context):
    ROOT, MOD = context.root, context.mod
    RELEASE_METADATA = context.metadata
    write = context.write
    zh, en = context.zh, context.en
    world_previous_keys = context.world_previous_keys
    world_metadata = context.world_metadata
    from localization_text import apply_text_overrides
    apply_text_overrides(ROOT, zh, en)
    for loc in (zh, en):
        for status_key in ('yongle_feed_decision_desc', 'yongle_feed_decision_tooltip'):
            if "[GetPlayer.Custom('yongle_availability')]" not in loc[status_key]:
                loc[status_key] += r"\n\n[GetPlayer.Custom('yongle_availability')]"
    from notification_objects import write_notification_objects
    write_notification_objects(write, MOD, zh, en)
    from world_docs import write_world_docs
    write_world_docs(ROOT, zh, world_previous_keys, world_metadata)
    from localization_layout import format_localization_files
    for language, loc in [('simp_chinese', zh), ('english', en)]:
        for path, text in format_localization_files(language, loc).items():
            write(path, text, True)

    (ROOT / 'yongle_dadian.mod').write_text(render_descriptor(RELEASE_METADATA, 'mod/yongle_dadian'), encoding='utf-8')

    # Preserve the selected Workshop cover as a project asset.
    cover = ROOT / 'assets' / RELEASE_METADATA['picture']
    if cover.exists():
        import shutil
        (MOD / RELEASE_METADATA['picture']).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(cover, MOD / RELEASE_METADATA['picture'])



def validate_generated(context):
    ROOT, MOD, GAME = context.root, context.mod, context.game
    zh, en = context.zh, context.en
    interaction, vanilla, allowed = context.interaction, context.vanilla, context.allowed
    world_metadata = context.world_metadata
    decision_storage_metadata = context.decision_storage_metadata
    # Structural smoke checks; these are not a replacement for CK3 runtime loading.
    files = list(MOD.rglob('*'))
    for path in files:
        if path.suffix not in ('.txt', '.gui'): continue
        text = path.read_text(encoding='utf-8-sig')
        clean = re.sub(r'"[^"\n]*"|#[^\n]*', '', text)
        balance = clean.count('{') - clean.count('}')
        if balance:
            relative = path.relative_to(MOD)
            native = GAME / relative
            manifest = json.loads((MOD / 'yongle_keeper_build.json').read_text(encoding='utf8'))
            assert relative.as_posix() in manifest['mirrors'] and native.is_file(), path
            original = re.sub(r'"[^"\n]*"|#[^\n]*', '', native.read_text(encoding='utf-8-sig'))
            assert original.count('{') - original.count('}') == balance, path
            print('Inherited native brace imbalance:', relative, balance)
    assert interaction.count('destroy_artifact_interaction = {') == 1
    assert 'yongle_feed_selected' in interaction
    assert 'ai_will_do' in interaction
    assert 'artifact_is_related_to_contract_tt' in interaction
    assert 'artifact_is_related_to_great_project_construction_tt' in interaction
    assert zh.keys() == en.keys()
    # All default-destruction conditions and the complete AI selection logic remain.
    _, _, original_interaction_body = block(vanilla, 'destroy_artifact_interaction')
    _, _, original_validity = block(original_interaction_body, 'has_valid_target_showing_failures_only')
    assert original_validity in interaction
    _, _, original_ai = block(original_interaction_body, 'ai_will_do')
    assert original_ai in interaction
    effects = (MOD / 'common/scripted_effects/yongle_effects.txt').read_text(encoding='utf-8-sig')
    assert effects.index('copy_artifact_modifiers = scope:yongle_food') < effects.index('destroy_owned_artifact = scope:yongle_food')
    assert 'on_artifact_changed_owner' not in effects
    assert effects.count('type = yongle_court_book') == 1
    assert 'old_trinket' not in effects
    # Each form conversion starts from an empty modifier list, copies the current
    # source exactly once, preserves the count/version, then deletes only the old
    # physical object after validating the replacement exists and belongs to root.
    form_effects = (MOD / 'common/scripted_effects/yongle_form_effects.txt').read_text(encoding='utf-8-sig')
    form_decisions = (MOD / 'common/decisions/yongle_form_decisions.txt').read_text(encoding='utf-8-sig')
    for form, target in (('personal', 'yongle_personal_book'), ('court', 'yongle_court_book'), ('estate', 'yongle_estate_book')):
        _, _, conversion = block(form_effects, f'yongle_to_{form}_effect')
        assert conversion.count('create_artifact = {') == 1
        assert conversion.count('destroy_owned_artifact = scope:yongle_form_source') == 1
        assert conversion.count('copy_artifact_modifiers = scope:yongle_form_source') == 1
        assert conversion.index('clear_artifact_modifiers = yes') < conversion.index('copy_artifact_modifiers = scope:yongle_form_source') < conversion.index('destroy_owned_artifact')
        assert 'value = scope:yongle_form_source.var:yongle_consumed_count' in conversion
        assert 'name = yongle_book_version value = 2' in conversion
        assert f'type = {target}' in conversion
        assert f'any_character_artifact = {{ this = scope:yongle_current artifact_type = {target} }}' in conversion
        assert conversion.index('name = yongle_display_book value = scope:yongle_current') < conversion.index('destroy_owned_artifact')
        assert 'is_equipped' not in conversion
        _, _, switch_decision = block(form_decisions, f'yongle_to_{form}_decision')
        assert 'is_ai = no' in switch_decision and 'has_variable = yongle_is_encyclopedia' in switch_decision
        assert f'yongle_to_{form}_effect = yes' in switch_decision
    assert "Artifact.Custom('yongle_form_location')" in zh['yongle_view_count']

    research_effects = (MOD / 'common/scripted_effects/yongle_research_effects.txt').read_text(encoding='utf-8-sig')
    research_events = (MOD / 'events/yongle_research_events.txt').read_text(encoding='utf-8-sig')
    decision = (MOD / 'common/decisions/yongle_feed_decision.txt').read_text(encoding='utf-8-sig')
    assert 'can_benefit_from_artifact' not in decision
    assert 'yongle_devour_effect' not in decision
    search_effects = (MOD / 'common/scripted_effects/yongle_search_effects.txt').read_text(encoding='utf-8-sig')
    _, _, initial_search = block(search_effects, 'yongle_find_scholars_effect')
    assert 'every_vassal_or_below' not in initial_search
    assert 'yongle_scholar_qualified_trigger' not in initial_search
    _, _, remote_batch = block(search_effects, 'yongle_search_remote_batch_effect')
    assert 'yongle_checks_left value = 32' in remote_batch
    assert 'yongle_rulers_checked < 4' in remote_batch
    assert 'id = yongle_research.0023 days = 1' in remote_batch
    for page in ('0021', '0022'):
        _, _, page_body = block(research_events, 'yongle_research.' + page)
        assert 'yongle_scholar_qualified_trigger' not in page_body
        assert 'can_benefit_from_artifact' not in page_body
        assert 'every_vassal_or_below' not in page_body
        assert page_body.count('name = yongle_research_choose_') == 3
        assert page_body.count('option = {') == 4
        assert 'name = yongle_research_back' in page_body
        assert 'name = yongle_research_more' not in page_body
        assert 'name = yongle_research_restart' not in page_body
    assert research_effects.index('limit = { yongle_can_finish_research_trigger = yes }') < research_effects.index('pay_short_term_gold = {')
    assert research_effects.count('pay_short_term_gold = {') == 1
    assert "GetPlayer.Custom('yongle_availability')" in zh['yongle_feed_decision_desc']
    assert "GetPlayer.Custom('yongle_availability')" in zh['yongle_feed_decision_tooltip']
    assert 'THIS.Char.MakeScope' not in zh['yongle_compile_date_tt']
    assert 'id = yongle_research.0131 days = 3' in research_effects
    assert 'id = yongle_research.0132 days = 3' in research_effects
    for number in ('0010', '0032', '0020'):
        _, _, story = block(research_events, 'yongle_research.' + number)
        assert 'yongle_find_scholars_effect = yes' not in story
        assert 'yongle_begin_remote_search_effect = yes' not in story
    assert 'target = scope:yongle_scholar' in research_effects and 'gold = yongle_helper_fee' in research_effects
    assert 'add_gold = -' not in research_effects
    _, _, fail_event = block(research_events, 'yongle_research.0003')
    assert 'add_gold' not in fail_event and 'destroy' not in fail_event
    # Validate delayed branches, payment isolation, and the shared entry gates.
    assert 'yongle_ready_trigger = yes' in decision
    assert interaction.count('yongle_ready_trigger = yes') == 2
    for result in ('0111', '0112'):
        assert f'id = yongle_research.{result} days = 7' in research_events
    for result in ('0011', '0012'):
        _, _, result_body = block(research_events, f'yongle_research.{result}')
        assert 'pay_short_term_gold' not in result_body
    _, _, finish = block(research_effects, 'yongle_finish_record_effect')
    assert finish.index('yongle_clear_research_effect') < finish.index('yongle_devour_effect')
    # Self-compilation must not execute mutation-dependent scopes during preview.
    _, _, self_confirmation = block(research_events, 'yongle_research.0011')
    assert 'trigger_event = yongle_research.0014' in self_confirmation
    assert 'yongle_start_compilation_effect' not in self_confirmation
    assert 'add_character_flag = yongle_self_record' not in self_confirmation
    _, _, self_start = block(research_events, 'yongle_research.0014')
    assert 'hidden = yes' in self_start and 'immediate = {' in self_start
    assert 'limit = { yongle_job_valid_trigger = yes }' in self_start
    assert self_start.index('add_character_flag = yongle_self_record') < self_start.index('yongle_start_compilation_effect')
    assert 'else = { yongle_cancel_research_effect = yes }' in self_start
    _, _, compilation = block(research_effects, 'yongle_start_compilation_effect')
    from check_compilation_terms import check_compilation_terms
    check_compilation_terms(MOD, block)
    assert 'add_character_modifier' not in finish
    _, _, clear_job = block(research_effects, 'yongle_clear_research_effect')
    assert 'remove_character_modifier = yongle_scholarly_exhaustion' in clear_job
    assert 'remove_variable = yongle_job_compiler' in clear_job
    assert 'yongle_record_cooldown' not in finish
    assert 'destroy_owned_artifact' not in compilation
    _, _, compilation_done = block(research_events, 'yongle_research.0041')
    assert 'yongle_finish_record_effect' not in compilation_done
    assert research_events.count('yongle_finish_record_effect = yes') == 0
    assert 'yongle_cooldown_due value = yes days = 30' in research_effects
    _, _, commission = block(research_effects, 'yongle_complete_helper_effect')
    assert 'yongle_start_compilation_effect' in commission
    assert 'yongle_finish_record_effect' not in commission
    assert 'yongle_cancel_research_effect = yes' in fail_event
    assert 'type = letter_event' not in research_events
    _, _, helper_challenge = block(research_effects, 'yongle_pay_and_record_effect')
    assert 'scope:yongle_scholar = {' in helper_challenge
    assert 'skill = learning' in helper_challenge
    assert 'value = yongle_helper_difficulty' in helper_challenge
    assert helper_challenge.index('pay_short_term_gold') < helper_challenge.index('duel = {')
    assert 'yongle_finish_record_effect' not in helper_challenge
    _, _, helper_success = block(research_events, 'yongle_research.0031')
    _, _, helper_failure = block(research_events, 'yongle_research.0032')
    assert 'yongle_complete_helper_effect' in helper_success
    assert 'yongle_complete_helper_effect' not in helper_failure
    assert 'yongle_finish_record_effect' not in helper_failure
    assert 'id = yongle_research.0026 days = 3' in helper_failure
    assert 'yongle_pay_and_record_effect = yes' not in helper_failure
    assert 'id = yongle_auto.1004 days = 2' in helper_failure
    assert 'yongle_can_finish_research_trigger' not in helper_failure
    _, _, helper_talk = block(research_events, 'yongle_research.0004')
    assert 'desc = yongle_helper_retry_desc' in helper_talk
    assert 'yongle_pay_and_record_effect = yes' in helper_talk
    assert 'yongle_can_finish_research_trigger = yes' in helper_talk
    assert 'name = yongle_helper_second_payment' in helper_talk
    assert 'name = yongle_research_pay' not in helper_talk
    _, _, second_failure = block(research_events, 'yongle_research.0033')
    assert second_failure.count('option = {') == 2
    assert 'stress_impact = { base = 10 }' in second_failure
    assert 'stress_impact = { base = 30 }' in second_failure
    assert 'yongle_pay_and_record_effect' not in second_failure
    _, _, final_talk = block(research_events, 'yongle_research.0005')
    assert 'name = yongle_helper_last_payment' in final_talk
    assert 'yongle_pay_and_record_effect = yes' in final_talk
    _, _, terminal_failure = block(research_events, 'yongle_research.0034')
    assert 'name = yongle_helper_wretch' in terminal_failure
    assert 'target = scope:yongle_scholar' in terminal_failure
    assert 'modifier = yongle_failed_compilation_opinion' in terminal_failure
    assert 'yongle_abandon_research_effect = yes' in terminal_failure
    assert 'destroy' not in terminal_failure and 'yongle_devour_effect' not in terminal_failure
    assert 'pay_short_term_gold' not in terminal_failure
    _, _, failure_router = block(research_events, 'yongle_research.0132')
    assert 'var:yongle_helper_attempts >= 3' in failure_router
    assert 'var:yongle_helper_attempts >= 2' in failure_router
    assert failure_router.index('>= 3') < failure_router.index('>= 2')
    assert helper_challenge.index('name = yongle_helper_attempts add = 1') < helper_challenge.index('pay_short_term_gold') < helper_challenge.index('duel = {')
    assert 'var:yongle_attempt_scholar = scope:yongle_scholar' in helper_challenge
    assert 'remove_variable = yongle_helper_attempts' in research_effects
    opinions = (MOD / 'common/opinion_modifiers/yongle_compilation_opinions.txt').read_text(encoding='utf-8-sig')
    assert 'opinion = -50' in opinions and 'imprisonment_reason = yes' in opinions
    assert 'execute_reason = yes' not in opinions and 'revoke_title_reason = yes' not in opinions

    assert helper_failure.count('option = {') == 2
    assert 'name = yongle_research_cancel' not in helper_failure
    assert 'pay_short_term_gold' not in commission
    assert 'yongle_can_finish_research_trigger' not in commission
    assert 'yongle_can_finish_research_trigger' not in helper_success
    assert compilation.count('scope:yongle_compiler = {') == 1
    assert 'else = { scope:yongle_scholar = { save_scope_as = yongle_compiler } }' in compilation

    all_events = '\n'.join(p.read_text(encoding='utf-8-sig') for p in (MOD / 'events').glob('*.txt'))
    event_ids = set(re.findall(r'(?m)^\s*(yongle[\w]*\.\d+)\s*=\s*\{', all_events))
    for event_id in re.findall(r'(?:trigger_event\s*=|id\s*=)\s*(yongle[\w]*\.\d+)', all_events):
        assert event_id in event_ids, event_id
    for key in re.findall(r'(?:title|desc|opening|custom_tooltip)\s*=\s*(yongle[\w.]+)', all_events) + re.findall(r'option\s*=\s*{\s*name\s*=\s*(yongle[\w.]+)', all_events):
        assert key in zh, key
    debug_decision = (MOD / 'common/decisions/yongle_debug_decisions.txt').read_text(encoding='utf-8-sig')
    debug_events = (MOD / 'events/yongle_debug_events.txt').read_text(encoding='utf-8-sig')
    assert debug_decision.count('is_equipped = no') == 3
    assert decision.count('is_equipped = no') == 3
    assert 'can_benefit_from_artifact' not in debug_decision
    assert 'tzm_is_protected' not in debug_decision
    assert 'destroy_owned_artifact' not in debug_decision
    assert 'trigger_event = yongle_debug.0001' in debug_decision
    assert debug_events.count('any_character_artifact = { this = scope:yongle_debug_target is_equipped = no }') == 2
    assert debug_events.count('destroy_owned_artifact = scope:yongle_debug_target') == 1
    assert 'destroy_artifact_aniconist_effect' not in debug_events
    assert 'add_gold' not in debug_events and 'copy_artifact_modifiers' not in debug_events
    for selection_decision in (decision, debug_decision):
        _, _, entry_validity = block(selection_decision, 'is_valid')
        assert 'selected_item' not in entry_validity
        _, _, default_selection = block(selection_decision, 'default_item')
        assert 'save_scope_as = selected_item' in default_selection
        _, _, selection_weight = block(selection_decision, 'ai_item_will_do')
        assert 'value = 10' in selection_weight
    management = (MOD / 'common/decisions/yongle_decisions.txt').read_text(encoding='utf-8-sig')
    _, _, obtain = block(management, 'yongle_obtain_decision')
    _, _, reader = block(management, 'yongle_manage_decision')
    _, _, obtain_visibility = block(obtain, 'is_shown')
    _, _, reader_visibility = block(reader, 'is_shown')
    assert 'NOT = { any_character_artifact = { has_variable = yongle_is_encyclopedia } }' in obtain_visibility
    assert 'any_character_artifact = { has_variable = yongle_is_encyclopedia }' in reader_visibility
    assert 'NOT' not in reader_visibility
    for path in files:
        if path.is_file() and path.suffix in ('.txt', '.gui', '.yml', '.json', '.mod'):
            assert 'ck3resonance' not in path.read_text(encoding='utf-8-sig'), path
            if path.suffix == '.yml':
                assert '[scope:' not in path.read_text(encoding='utf-8-sig'), path
    from check_automatic import check_automatic
    check_automatic(MOD, block)
    from notification_objects import check_notification_objects
    check_notification_objects(MOD, zh)
    from catalogue import check_catalogue
    check_catalogue(MOD, block)
    from military_studies import check_military_studies
    check_military_studies(MOD, GAME, context.zh, context.en)
    from keeper_lifecycle import check_keeper_lifecycle
    check_keeper_lifecycle(MOD, block)
    from keeper_isolation import check_keeper_isolation
    check_keeper_isolation(MOD)
    from archive_privacy import check_archive_privacy
    check_archive_privacy(MOD, GAME)

    from selection_ui import check_selection_ui
    check_selection_ui(MOD, block)

    from world_check import check_world
    world_check_result = check_world(MOD, block, world_metadata, zh)
    from ledger_debug import check_ledger_debug
    check_ledger_debug(MOD, block)
    from decision_storage import check_decision_storage
    check_decision_storage(MOD, decision_storage_metadata)
    print('Painted-world checks:', world_check_result)
    from check_prisoner_automation import check_prisoner_automation
    print('Prisoner automation checks:', check_prisoner_automation(MOD, block))
    from check_audit_boundaries import check_audit_boundaries
    print('Audit boundary checks:', check_audit_boundaries(MOD, block))
    from check_integer_rewards import check_integer_rewards
    print('Integer reward checks:', check_integer_rewards(MOD, GAME, block))
    from world_display import check_world_display
    print('Native display checks:', check_world_display(MOD, block))

    from knight_isolation import check_knight_isolation
    print('Knight isolation checks:', check_knight_isolation(MOD, GAME))
    from knight_identity import check_knight_identity
    print('Knight identity checks:', check_knight_identity(MOD))
    from persuasion import check_persuasion
    print('Persuasion checks:', check_persuasion(MOD))
    from painted_knights import check_painted_knights
    print('Painted knight checks:', check_painted_knights(MOD, GAME, block, world_metadata['traits']))
    from check_war_callbacks import check_war_callbacks
    print('War integration checks:', check_war_callbacks(MOD, GAME))

    from check_namespace import check_namespace
    print('Namespace mapping checks:', check_namespace(ROOT))
    from check_portable_release import check_portable_release
    print('Portable release checks:', check_portable_release(MOD, GAME))
    from check_native_boundaries import check_native_boundaries
    print('Vanilla boundary checks:', check_native_boundaries(MOD, GAME))

    import unittest
    from test_localization_safety import LocalizationSafetyTests
    assert unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(LocalizationSafetyTests)).wasSuccessful()
    from test_script_tools import BlockTests, PatchTests
    common_suite = unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(BlockTests), unittest.defaultTestLoader.loadTestsFromTestCase(PatchTests)])
    assert unittest.TextTestRunner(verbosity=1).run(common_suite).wasSuccessful()
    from test_build_pipeline import PipelineTests, ImportTests
    pipeline_suite = unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(PipelineTests), unittest.defaultTestLoader.loadTestsFromTestCase(ImportTests)])
    assert unittest.TextTestRunner(verbosity=1).run(pipeline_suite).wasSuccessful()
    from check_script_tools import check_script_tools
    print('Common script tools:', check_script_tools(ROOT))


def map_localization(context):
    ROOT, MOD, GAME = context.root, context.mod, context.game
    from check_namespace import check_namespace
    from localization_safety import apply_localization_safety
    print('Localization safety checks:', apply_localization_safety(ROOT, MOD, GAME))


def validate_release(context):
    ROOT, MOD, GAME = context.root, context.mod, context.game
    RELEASE_METADATA = context.metadata
    from check_namespace import check_namespace
    print('Post-mapping namespace checks:', check_namespace(ROOT))
    print('Release metadata checks:', check_release_metadata(ROOT, MOD, RELEASE_METADATA))
    from check_florin import check_florin
    print('Florin branch checks:', check_florin(MOD, GAME, block))
    from check_audit_fixes import check_audit_fixes
    print('Audit fix checks:', check_audit_fixes(MOD))


def package_release(context):
    from release_manifest import package_release as create_package
    # These four outputs are written directly by asset / report producers.
    context.produced_files.update((
        context.metadata['picture'],
        'gfx/interface/icons/traits/yongle_painted_knight_trait.dds',
        'yongle_keeper_build.json',
        'yongle_localization_build.json',
    ))
    native_inputs = context.native_inputs.records()
    recorded = {row['path'] for row in native_inputs}
    native_mirrors = {path for path in context.isolation_manifest['mirrors']
                      if (context.game / path).is_file()}
    if missing := native_mirrors - recorded:
        raise ValueError(f'Native mirror sources missing from provenance: {sorted(missing)}')
    manifest = create_package(context.root, context.metadata, context.produced_files,
                              native_inputs=native_inputs)
    print(f'Recorded {len(native_inputs)} native inputs.')
    print(f"Built {len(manifest['runtime'])} mod files. Structural checks passed. No game files changed.")


def build_stages():
    """Keep the historical writer/patcher order; dependencies reject reordering."""
    return (
        Stage(
            name='prepare',
            action=prepare,
            requires=(),
            provides=('metadata',),
        ),
        Stage(
            name='base',
            action=generate_base,
            requires=('metadata',),
            provides=('base-scripts', 'base-text', 'source-interaction', 'artifact-filter'),
            files=('descriptor.mod', 'common/scripted_effects/yongle_effects.txt'),
        ),
        Stage(
            name='features',
            action=generate_features,
            requires=('metadata', 'base-scripts', 'base-text', 'artifact-filter'),
            provides=('feature-scripts', 'world-rules'),
            files=('events/yongle_world_events.txt', 'events/yongle_war_history_events.txt'),
        ),
        Stage(
            name='isolation',
            action=apply_isolation,
            requires=('metadata', 'feature-scripts', 'world-rules', 'base-text'),
            provides=('isolated-scripts', 'storage-rules'),
            files=('yongle_keeper_build.json',),
        ),
        Stage(
            name='localization',
            action=write_localization,
            requires=('metadata', 'isolated-scripts', 'storage-rules', 'world-rules', 'base-text'),
            provides=('localized-scripts', 'localized-text', 'release-documents'),
            files=('localization/english/yongle_book_l_english.yml',
                   'localization/simp_chinese/yongle_book_l_simp_chinese.yml'),
        ),
        Stage(
            name='validation',
            action=validate_generated,
            requires=('metadata', 'localized-scripts', 'localized-text', 'source-interaction', 'artifact-filter', 'world-rules', 'storage-rules'),
            provides=('validated-scripts',),
        ),
        Stage(
            name='mapping',
            action=map_localization,
            requires=('metadata', 'validated-scripts'),
            provides=('mapped-scripts',),
            files=('yongle_localization_build.json',),
        ),
        Stage(
            name='release-checks',
            action=validate_release,
            requires=('metadata', 'mapped-scripts', 'release-documents'),
            provides=('verified-release',),
        ),
        Stage(
            name='package',
            action=package_release,
            requires=('metadata', 'verified-release', 'release-documents'),
            provides=('release-package',),
        ),
    )


def main(*, root=ROOT, game=GAME):
    game = Path(game).resolve()
    recorder = NativeInputRecorder(game)
    context = BuildContext(Path(root), game, native_inputs=recorder)
    context.completed_stages = run_pipeline(context, build_stages(), stage_scope=recorder.stage)
    return context


if __name__ == '__main__':
    main()
