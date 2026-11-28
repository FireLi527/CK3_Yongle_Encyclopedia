"""Keep archived originals out of ownership notifications and claim lists."""
from script_blocks import blocks
from script_sources import effective_files


def write_archive_privacy(write, mod, roots):
    relative = 'inventory_on_actions.txt'
    source = effective_files(roots, 'common/on_action')[relative]
    text = source.read_text(encoding='utf-8-sig')
    guards = {
        'on_artifact_changed_owner': 'NOT = { has_variable = yongle_catalogue_snapshot }',
        'on_artifact_claim_gained': 'scope:artifact = { NOT = { has_variable = yongle_catalogue_snapshot } }',
        'on_artifact_claim_lost': 'scope:artifact = { NOT = { has_variable = yongle_catalogue_snapshot } }',
    }
    changed = set()
    for name, _, opening, end in reversed(list(blocks(text))):
        if name not in guards: continue
        body = text[opening + 1:end - 1]
        for child, _, a, b in reversed(list(blocks(body))):
            if child == 'effect':
                body = body[:a + 1] + '\n        if = { limit = { ' + guards[name] + ' }\n' + body[a + 1:b - 1] + '\n        }\n' + body[b - 1:]
                changed.add(name)
        text = text[:opening + 1] + body + text[end - 1:]
    assert changed == guards.keys(), changed
    target = 'common/on_action/' + relative
    write(target, text, True)
    write('common/on_action/yongle_archive_recovery.txt', '''
on_artifact_changed_owner = { on_actions = { yongle_recover_archived_artifact } }
yongle_recover_archived_artifact = {
    trigger = { has_variable = yongle_catalogue_snapshot }
    effect = { yongle_catalogue_return_to_keeper_effect = yes }
}
''', True)
    write('common/scripted_effects/yongle_archive_privacy_effects.txt', '''
# Artifact root. Compare actual ownership so the nested callback is a no-op.
yongle_catalogue_return_to_keeper_effect = {
    if = {
        limit = { has_variable = yongle_catalogue_snapshot }
        if = {
            limit = { exists = global_var:yongle_archive_keeper }
            if = {
                limit = {
                    global_var:yongle_archive_keeper = { is_alive = yes yongle_is_archive_keeper_trigger = yes }
                    NOT = { artifact_owner ?= global_var:yongle_archive_keeper }
                }
                if = { limit = { is_equipped = yes } unequip_artifact_from_owner = yes }
                set_variable = { name = suppress_artifact_notifications value = yes }
                set_variable = { name = artifact_prevent_transfer value = yes }
                set_should_decay = no
                set_owner = { target = global_var:yongle_archive_keeper generate_history = no }
                yongle_catalogue_clear_claims_effect = yes
            }
        }
    }
}

# Artifact root. Remove claims only on an archived original.
yongle_catalogue_clear_claims_effect = {
    if = {
        limit = { has_variable = yongle_catalogue_snapshot }
        save_scope_as = yongle_claim_record
        every_artifact_claimant = {
            remove_personal_artifact_claim = scope:yongle_claim_record
            if = {
                limit = { exists = house }
                house = {
                    if = {
                        limit = { has_house_artifact_claim = scope:yongle_claim_record }
                        remove_house_artifact_claim = scope:yongle_claim_record
                    }
                }
            }
        }
    }
}
# Character root. Also clear direct house claims, including old recorded items.
yongle_catalogue_refresh_privacy_effect = {
    hidden_effect = {
        global_var:yongle_archive_keeper ?= {
            if = {
                limit = { yongle_is_archive_keeper_trigger = yes is_alive = yes }
                if = { limit = { NOT = { has_trait = physique_good_3 } } add_trait = physique_good_3 }
            }
            every_character_artifact = {
                limit = { has_variable = yongle_catalogue_snapshot }
                set_variable = { name = suppress_artifact_notifications value = yes }
                yongle_catalogue_clear_claims_effect = yes
            }
        }
        save_scope_as = yongle_catalogue_reader
        every_personal_claimed_artifact = {
            limit = { has_variable = yongle_catalogue_snapshot }
            save_scope_as = yongle_claim_record
            scope:yongle_catalogue_reader = { remove_personal_artifact_claim = scope:yongle_claim_record }
        }
        if = {
            limit = { exists = house }
            house = {
                save_scope_as = yongle_claim_house
                every_house_claimed_artifact = {
                    limit = { has_variable = yongle_catalogue_snapshot }
                    save_scope_as = yongle_claim_record
                    scope:yongle_claim_house = { remove_house_artifact_claim = scope:yongle_claim_record }
                }
            }
        }
    }
}
''', True)
    return [target]


def check_archive_privacy(mod, game):
    from script_sources import release_roots
    source = effective_files(release_roots(game, mod), 'common/on_action')['inventory_on_actions.txt']
    original = source.read_text(encoding='utf-8-sig')
    generated = (mod / 'common/on_action/inventory_on_actions.txt').read_text(encoding='utf-8-sig')
    before = {n: original[a + 1:b - 1] for n, _, a, b in blocks(original)}
    after = {n: generated[a + 1:b - 1] for n, _, a, b in blocks(generated)}
    assert before.keys() == after.keys()
    guarded = {'on_artifact_changed_owner', 'on_artifact_claim_gained', 'on_artifact_claim_lost'}
    for name, body in before.items():
        if name not in guarded:
            assert body == after[name], name
            continue
        old_fields = {n: body[a + 1:b - 1] for n, _, a, b in blocks(body)}
        new_fields = {n: after[name][a + 1:b - 1] for n, _, a, b in blocks(after[name])}
        for field, value in old_fields.items():
            if field != 'effect': assert new_fields[field] == value
        effect = new_fields['effect']
        assert len(list(blocks(effect))) == 1
        assert list(blocks(effect))[0][0] == 'if'
        assert 'NOT = { has_variable = yongle_catalogue_snapshot }' in effect
        assert old_fields['effect'] in effect
    record = (mod / 'common/scripted_effects/yongle_catalogue_effects.txt').read_text(encoding='utf-8-sig')
    assert record.index('name = suppress_artifact_notifications') < record.index('set_owner =') < record.index('yongle_catalogue_clear_claims_effect = yes')
    cleanup = (mod / 'common/scripted_effects/yongle_archive_privacy_effects.txt').read_text(encoding='utf-8-sig')
    assert 'every_personal_claimed_artifact' in cleanup and 'every_house_claimed_artifact' in cleanup
    assert cleanup.count('limit = { has_variable = yongle_catalogue_snapshot }') == 5
    recovered = next(cleanup[a + 1:b - 1] for name, _, a, b in blocks(cleanup)
                     if name == 'yongle_catalogue_return_to_keeper_effect')
    assert 'NOT = { artifact_owner ?= global_var:yongle_archive_keeper }' in recovered
    assert recovered.index('exists = global_var:yongle_archive_keeper') < recovered.index('set_owner =')
    assert recovered.count('set_owner =') == 1 and 'create_artifact' not in recovered

    # Several claimants may share a house, or only have personal claims.
    assert 'limit = { has_house_artifact_claim = scope:yongle_claim_record }' in cleanup
