"""Player-only, owner-scoped emergency artifact deletion. No mod-specific checks."""

def write_debug_module(write, zh, en):
    write('common/decisions/yongle_debug_decisions.txt', '''
yongle_debug_erase_artifact_decision = {
    picture = { reference = "gfx/interface/illustrations/decisions/decision_smith.dds" }
    desc = yongle_debug_erase_artifact_decision_desc
    selection_tooltip = yongle_debug_erase_artifact_decision_tooltip
    confirm_text = yongle_debug_erase_artifact_decision_confirm
    is_shown = { is_ai = no is_alive = yes }
    # Selection is validated by the widget/confirmation, not the decision list.
    is_valid = { has_any_artifact = yes }
    widget = {
        gui = "decision_view_widget_select_artifact"
        controller = select_scope_object
        setup_items = {
            scope:actor = {
                # Hide equipped and displayed artifacts without an extra tooltip.
                every_character_artifact = { limit = { is_equipped = no } add_to_list = item_list }
            }
        }
        default_item = {
            scope:actor = {
                random_character_artifact = { limit = { is_equipped = no } save_scope_as = selected_item }
            }
        }
        is_item_valid = { is_equipped = no }
        ai_item_will_do = { value = 10 }
    }
    effect = {
        if = {
            limit = { exists = scope:selected_item }
            scope:selected_item = { save_scope_as = yongle_debug_target }
            trigger_event = yongle_debug.0001
        }
    }
    ai_check_interval = 0
}
''', True)
    write('events/yongle_debug_events.txt', '''
namespace = yongle_debug
yongle_debug.0001 = {
    type = character_event
    title = yongle_debug_erase_title
    desc = yongle_debug_erase_desc
    theme = stewardship
    left_portrait = root
    option = {
        name = yongle_debug_erase_confirm
        # Scope may remain in a pending event after an ownership change.
        trigger = {
            exists = scope:yongle_debug_target
            any_character_artifact = { this = scope:yongle_debug_target is_equipped = no }
        }
        show_as_unavailable = { always = yes }
        if = {
            limit = {
                exists = scope:yongle_debug_target
                any_character_artifact = { this = scope:yongle_debug_target is_equipped = no }
            }
            if = {
                limit = { scope:yongle_debug_target = { has_variable = yongle_is_encyclopedia } }
                remove_variable = yongle_display_book
            }
            # Native effect; does not call the vanilla/modded dismantling helper.
            destroy_owned_artifact = scope:yongle_debug_target
            custom_tooltip = yongle_debug_erased_tt
        }
    }
    option = { name = yongle_debug_erase_cancel }
}
''', True)
    zh.update({
        'yongle_debug_erase_artifact_decision':'【DEBUG】强制抹除宝物',
        'yongle_debug_erase_artifact_decision_desc':'清理停用模组后残留或无法普通拆毁的宝物。选择一件后，进入最终确认事件；不收费、不返还金钱或虔诚，也不收录属性。',
        'yongle_debug_erase_artifact_decision_tooltip':'选择一件自己持有的宝物，进入强制抹除确认',
        'yongle_debug_erase_artifact_decision_confirm':'检查所选宝物，进入确认',
        'yongle_debug_erase_title':'DEBUG · 确认强制抹除',
        'yongle_debug_erase_desc':r'即将永久抹除：[yongle_debug_target.GetName]\n\n此操作直接删除宝物，绕过普通拆毁交互与其模组限制。\n\n不会将属性收录进《永乐大典》，也不会发放任何拆毁收益。若抹除《永乐大典》本身，其中已收录的修正也会一并失去。\n\n确认要删除这件宝物吗？',
        'yongle_debug_erase_confirm':'确认：永久抹除这件宝物',
        'yongle_debug_erase_cancel':'取消，保留宝物',
        'yongle_debug_erased_tt':'所选宝物被永久抹除，无收益、不收录属性。',
        'yongle_debug_erase_artifact_decision_no_item_selected':'没有可选的自有宝物。',
    })
    en.update({
        'yongle_debug_erase_artifact_decision':'[DEBUG] Force Erase Artifact',
        'yongle_debug_erase_artifact_decision_desc':'Remove artifacts left by disabled mods or blocked from normal dismantling. Selecting one opens a final confirmation event. No cost, rewards or modifier recording.',
        'yongle_debug_erase_artifact_decision_tooltip':'Choose an owned artifact for forced-erasure confirmation',
        'yongle_debug_erase_artifact_decision_confirm':'Review Selected Artifact',
        'yongle_debug_erase_title':'DEBUG: Confirm Forced Erasure',
        'yongle_debug_erase_desc':r'Permanently erase: [yongle_debug_target.GetName]\n\nThis directly deletes the artifact, bypassing ordinary dismantling interactions and their mod restrictions. \n\nNo modifiers are recorded in the Encyclopedia and no rewards are granted. Erasing the Encyclopedia itself also removes its accumulated modifiers.\n\nDelete this artifact?',
        'yongle_debug_erase_confirm':'Confirm: Permanently Erase This Artifact',
        'yongle_debug_erase_cancel':'Cancel and Keep the Artifact',
        'yongle_debug_erased_tt':'The selected artifact is permanently erased. No rewards or recorded modifiers.',
        'yongle_debug_erase_artifact_decision_no_item_selected':'No owned artifact is available for selection.',
    })
