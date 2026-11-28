"""Artifact-only decision picker and conditional completion portrait."""
from script_patch import PatchContext

from script_blocks import blocks


def write_selection_ui(write, mod, game):
    widget = (game / 'gui/decision_view_widgets/decision_view_widget_select_artifact.gui').read_text(encoding='utf-8-sig')
    widget = PatchContext('gui/decision_view_widgets/yongle_select_artifact.gui', 'selection_ui.patch').replace(widget, 'decision_view_widget_select_artifact', 'yongle_select_artifact', expected=1)
    widget = PatchContext('gui/decision_view_widgets/yongle_select_artifact.gui', 'selection_ui.patch').replace(widget, 'tooltip = "[SelectScopeObjectEntry.GetTooltip]"', '''datacontext = "[SelectScopeObjectEntry.GetScopeObject.Artifact]"
                        visible = "[Artifact.IsValid]"
                        tooltipwidget = { artifact_tooltip = {} }''', expected=1)
    widget = PatchContext('gui/decision_view_widgets/yongle_select_artifact.gui', 'selection_ui.patch').replace(widget, 'text = "[Artifact.GetName]"', 'alwaystransparent = yes\n                                    text = "[Artifact.GetNameNoTooltip]"', expected=1)
    write('gui/decision_view_widgets/yongle_select_artifact.gui', widget, True)
    for path in ('common/decisions/yongle_feed_decision.txt', 'common/decisions/yongle_debug_decisions.txt'):
        text = (mod / path).read_text(encoding='utf-8-sig')
        text = PatchContext(path, 'selection_ui.patch').replace(text, 'gui = "decision_view_widget_select_artifact"', 'gui = "yongle_select_artifact"', expected=1)
        # The controller has generic list/scope names shared with other picker
        # types. Start with only this decision's owned artifact candidates.
        text = PatchContext(path, 'selection_ui.patch').replace(text, 'setup_items = {', '''setup_items = {
            every_in_list = { list = item_list remove_from_list = item_list }''', expected=1)
        text = PatchContext(path, 'selection_ui.patch').replace(text, 'default_item = {', 'default_item = {\n            clear_saved_scope = selected_item', expected=1)
        text = PatchContext(path, 'selection_ui.patch').replace(text, 'is_item_valid = {', '''is_item_valid = {
            scope:actor = { any_character_artifact = { this = root } }''', expected=1)
        text = PatchContext(path, 'selection_ui.patch').replace(text, 'limit = { exists = scope:selected_item }', '''limit = {
                exists = scope:selected_item
                any_character_artifact = { this = scope:selected_item }
            }''', expected=1)
        write(path, text, True)
    path = 'events/yongle_research_events.txt'
    text = (mod / path).read_text(encoding='utf-8-sig')
    marker = '    right_portrait = scope:yongle_compiler'
    assert text.count(marker) == 1
    text = PatchContext(path, 'selection_ui.patch').replace(text, marker, '''    right_portrait = {
        trigger = {
            exists = scope:yongle_compiler
            NOT = { scope:yongle_compiler = root }
        }
        character = scope:yongle_compiler
    }''', expected=1)
    write(path, text, True)


def check_selection_ui(mod, block):
    widget = (mod / 'gui/decision_view_widgets/yongle_select_artifact.gui').read_text(encoding='utf-8-sig')
    assert 'SelectScopeObjectEntry.GetScopeObject.Artifact' in widget
    assert 'visible = "[Artifact.IsValid]"' in widget
    assert 'artifact_tooltip = {}' in widget
    assert '[Artifact.GetNameNoTooltip]' in widget
    assert '[Artifact.GetName]' not in widget and 'SelectScopeObjectEntry.GetTooltip' not in widget
    for path in ('common/decisions/yongle_feed_decision.txt', 'common/decisions/yongle_debug_decisions.txt'):
        text = (mod / path).read_text(encoding='utf-8-sig')
        assert 'gui = "yongle_select_artifact"' in text
        _, _, setup = block(text, 'setup_items')
        assert setup.index('remove_from_list = item_list') < setup.index('every_character_artifact')
        _, _, default = block(text, 'default_item')
        assert default.index('clear_saved_scope = selected_item') < default.index('save_scope_as = selected_item')
        _, _, valid = block(text, 'is_item_valid')
        assert 'scope:actor = { any_character_artifact = { this = root } }' in valid
        _, _, effect = block(text, 'effect')
        assert effect.index('any_character_artifact = { this = scope:selected_item }') < effect.index('save_scope_as =')
    text = (mod / 'events/yongle_research_events.txt').read_text(encoding='utf-8-sig')
    _, _, completion = block(text, 'yongle_research.0041')
    _, _, portrait = block(completion, 'right_portrait')
    assert 'exists = scope:yongle_compiler' in portrait
    assert 'NOT = { scope:yongle_compiler = root }' in portrait
    assert 'character = scope:yongle_compiler' in portrait
