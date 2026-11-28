"""Pre-inheritance storage handover. Reuses artifact IDs, never copies bonuses."""


def write_keeper_lifecycle(write):
    write('common/on_action/yongle_keeper_on_actions.txt', '''
# on_death's root is documented as just about to die, before succession.
# Append a uniquely named child instead of replacing vanilla death effects.
on_death = {
    on_actions = { yongle_keeper_before_death }
}
yongle_keeper_before_death = {
    trigger = {
        yongle_is_archive_keeper_trigger = yes
        NOT = { has_character_flag = yongle_keeper_handed_over }
    }
    effect = { yongle_keeper_handover_effect = yes }
}
''', True)
    write('common/scripted_effects/yongle_keeper_lifecycle_effects.txt', '''
yongle_keeper_handover_effect = {
    if = {
        limit = {
            yongle_is_archive_keeper_trigger = yes
            NOT = { has_character_flag = yongle_keeper_handed_over }
        }
        add_character_flag = yongle_keeper_handed_over
        save_scope_as = yongle_departing_keeper
        clear_saved_scope = yongle_next_keeper
        # The old keeper is still present and has a valid province here.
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
            save_scope_as = yongle_next_keeper
        }
        if = {
            limit = { exists = scope:yongle_next_keeper }
            scope:yongle_next_keeper = { add_character_flag = yongle_archive_keeper }
            # Change the singleton before moving artifacts. Every generation
            # receives the same role and is protected by this same death hook.
            set_global_variable = { name = yongle_archive_keeper value = scope:yongle_next_keeper }
            every_character_artifact = {
                limit = { has_variable = yongle_catalogue_snapshot }
                if = { limit = { is_equipped = yes } unequip_artifact_from_owner = yes }
                set_should_decay = no
                set_variable = { name = suppress_artifact_notifications value = yes }
                set_owner = { target = scope:yongle_next_keeper generate_history = no }
            }
            debug_log = "YONGLE STORAGE: transferred archived originals to a new keeper before death"
        }
        else = {
            remove_character_flag = yongle_keeper_handed_over
            debug_log = "YONGLE STORAGE: successor creation failed; storage handover was not completed"
        }
    }
}
''', True)


def check_keeper_lifecycle(mod, block):
    hooks = (mod / 'common/on_action/yongle_keeper_on_actions.txt').read_text(encoding='utf-8-sig')
    text = (mod / 'common/scripted_effects/yongle_keeper_lifecycle_effects.txt').read_text(encoding='utf-8-sig')
    _, _, hook = block(hooks, 'on_death')
    assert 'on_actions = { yongle_keeper_before_death }' in hook
    assert 'effect = {' not in hook  # Never replace the game's main death effect.
    assert 'NOT = { has_character_flag = yongle_keeper_handed_over }' in text
    assert 'trait = yongle_archive_keeper_trait' in text
    assert 'add_character_flag = yongle_archive_keeper' in text
    assert text.index('name = yongle_archive_keeper value = scope:yongle_next_keeper') < text.index('every_character_artifact = {')
    assert 'limit = { has_variable = yongle_catalogue_snapshot }' in text
    assert 'set_owner = { target = scope:yongle_next_keeper generate_history = no }' in text
    for forbidden in ('create_artifact', 'copy_artifact_modifiers', 'yongle_devour_effect', 'destroy_owned_artifact', 'add_gold'):
        assert forbidden not in text
