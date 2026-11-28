"""Fieldwork encounter rules. Text is in texts/military-encounters.json."""

from military_study_catalogue import REGIMENTS

TEMPORARY_BONUS_YEARS = 10
TRAIT_REWARD_XP = 50


def temporary_bonus(name):
    return f'yongle_maa_grant_temporary_bonus_effect = {{ MODIFIER = yongle_maa_{name} }}'


def trait_reward(trait):
    return f'yongle_maa_grant_study_trait_effect = {{ TRAIT = {trait} }}'


def tourney_reward(track):
    return f'yongle_maa_grant_study_tourney_effect = {{ TRACK = {track} }}'


def trait_study(trait):
    if trait == 'forder':
        return trait_reward(trait)
    reward = temporary_bonus(f'trait_study_{trait}')
    if trait == 'military_engineer':
        return reward + ' ' + trait_reward(trait)
    return reward


EXTRA_RATIONS_EFFECT = """
        if = {
            limit = { has_government = landless_adventurer_government }
            change_provisions = minor_provisions_loss
        }
        else = { add_stress = 12 }
"""

KNIGHT_TRIAL_EFFECT = """
        duel = {
            skill = martial
            value = medium_skill_rating
            50 = {
                compare_modifier = { value = scope:duel_value multiplier = 3.5 min = -49 }
                min = 5
                desc = yongle_maa_knight_trial_success
                scope:yongle_maa_encounter_knight ?= {
                    yongle_maa_grant_temporary_bonus_effect = { MODIFIER = yongle_maa_shared_drills }
                    yongle_maa_grant_study_trait_effect = { TRAIT = lifestyle_blademaster }
                }
                add_martial_lifestyle_xp = 50
            }
            50 = {
                compare_modifier = { value = scope:duel_value multiplier = -3.5 min = -49 }
                min = 5
                desc = yongle_maa_knight_trial_failure
                scope:yongle_maa_encounter_knight ?= {
                    increase_wounds_no_death_effect = { REASON = accident }
                }
                add_stress = 12
            }
        }
"""

KNIGHT_EVENTS = (34, 35)

# Event ID, followed by (recording chance change, effect, requirement) for each option.
EVENTS = (
    (10, (
        (10, 'add_stress = 8 ' + temporary_bonus('shared_drills') + ' ' + trait_reward('lifestyle_blademaster'), ''),
        (3, 'add_prestige = 50', ''),
    )),
    (11, (
        (10, 'add_stress = 8 add_learning_lifestyle_xp = 50', ''),
        (4, '', ''),
    )),
    (12, (
        (6, trait_study('forder'), ''),
        (2, 'add_martial_lifestyle_xp = 50 ' + trait_study('strategist'), 'martial >= 12'),
    )),
    (13, (
        (4, 'add_stress = 8 ' + trait_study('aggressive_attacker'), ''),
        (7, trait_study('unyielding_defender'), ''),
    )),
    (14, (
        (11, 'remove_short_term_gold = 10', 'short_term_gold >= 10'),
        (4, temporary_bonus('rehearsed_drills'), ''),
    )),
    (15, (
        (3, 'add_martial_lifestyle_xp = 100 ' + temporary_bonus('staff_planning') + ' ' + tourney_reward('wit'), 'martial >= 15'),
        (6, '', ''),
    )),
    (16, (
        (6, trait_study('forest_fighter'), 'scope:yongle_maa_encounter_activity.activity_location ?= { NOT = { terrain = jungle } }'),
        (6, 'add_stress = 6 ' + trait_study('jungle_stalker'), 'scope:yongle_maa_encounter_activity.activity_location ?= { terrain = jungle }'),
        (-3, 'add_stress = -10', ''),
    )),
    (17, (
        (7, 'remove_short_term_gold = 15', 'short_term_gold >= 15'),
        (2, 'add_learning_lifestyle_xp = 50', ''),
    )),
    (18, (
        (4, 'add_diplomacy_lifestyle_xp = 50 ' + temporary_bonus('drill_mediator'), 'diplomacy >= 12'),
        (2, '', ''),
    )),
    (19, (
        (1, 'add_piety = 50 ' + trait_study('holy_warrior'), ''),
        (6, '', ''),
    )),
    (20, (
        (-4, 'add_piety = 100', ''),
        (5, '', ''),
    )),
    (21, (
        (7, '', ''),
        (2, 'add_martial_lifestyle_xp = 50 ' + tourney_reward('bow'), ''),
    )),
    (22, (
        (4, 'add_martial_lifestyle_xp = 50 ' + temporary_bonus('shield_practice') + ' ' + tourney_reward('foot'), 'prowess >= 10'),
        (6, '', ''),
    )),
    (23, (
        (7, '', ''),
        (2, temporary_bonus('route_notes') + ' ' + tourney_reward('horse'), ''),
    )),
    (24, (
        (9, 'add_character_modifier = { modifier = yongle_maa_workshop_fatigue days = 60 }', ''),
        (1, 'add_learning_lifestyle_xp = 100 ' + trait_study('military_engineer'), ''),
    )),
    (25, (
        (3, 'add_stress = 10 ' + trait_study('reckless'), ''),
        (7, trait_study('cautious_leader'), ''),
    )),
    (26, (
        (4, 'add_stress = 8 ' + trait_study('desert_warrior'), ''),
        (7, temporary_bonus('signal_notes'), ''),
    )),
    (27, (
        (2, 'add_prestige = 50 ' + trait_study('reaver'), ''),
        (6, trait_study('overseer'), ''),
    )),
    (28, (
        (5, trait_study('flexible_leader'), ''),
        (3, 'add_learning_lifestyle_xp = 50 ' + trait_study('organizer'), ''),
    )),
    (29, (
        (4, 'add_prestige = 50', ''),
        (6, '', ''),
    )),
    (30, (
        (6, trait_study('rough_terrain_expert'), ''),
        (2, 'add_martial_lifestyle_xp = 100 ' + temporary_bonus('marching_studies') + ' ' + trait_study('open_terrain_expert'), 'martial >= 12'),
        (4, trait_study('open_terrain_expert'), ''),
    )),
    (31, (
        (-4, 'add_prestige = 100 ' + temporary_bonus('public_drill') + ' ' + trait_study('gallant'), ''),
        (7, '', ''),
    )),
    (32, (
        (7, 'add_character_modifier = { modifier = yongle_maa_late_watch days = 45 }', ''),
        (-2, 'add_stress = -10', ''),
    )),
    (33, (
        (2, 'add_martial_lifestyle_xp = 50 ' + trait_study('logistician'), ''),
        (7, EXTRA_RATIONS_EFFECT, ''),
        (-2, 'add_stress = -8', ''),
    )),
    (34, (
        (6, KNIGHT_TRIAL_EFFECT, 'scope:yongle_maa_encounter_knight ?= { yongle_maa_attending_knight_trigger = yes }'),
        (3, '', ''),
    )),
    (35, (
        (3, 'scope:yongle_maa_encounter_knight ?= { add_opinion = { target = root modifier = yongle_maa_trained_together years = 2 } add_stress = -12 } add_stress = -8',
         'scope:yongle_maa_encounter_knight ?= { yongle_maa_attending_knight_trigger = yes }'),
        (7, 'add_stress = 8', ''),
    )),
    (36, (
        (4, 'add_stress = 8 ' + trait_study('winter_soldier'), ''),
        (6, '', ''),
    )),
)


ENCOUNTER_LOCATIONS = {
    12: 'is_riverside_province = yes',
    16: 'OR = { terrain = forest terrain = taiga terrain = jungle }',
    26: 'OR = { terrain = drylands terrain = desert terrain = desert_mountains terrain = oasis }',
    36: 'has_winter_trigger = yes',
}


# A regiment may satisfy several topics. Entries without a topic use only
# their existing location and participant requirements.
ENCOUNTER_FILTERS = {
    10: 'foot_drill',
    19: 'religious',
    20: 'religious',
    21: 'bow_drill',
    22: 'shield_line',
    23: 'horse_drill',
    24: 'siege_equipment',
}

TOPIC_CATEGORIES = {
    'foot_drill': {'heavy_infantry', 'pikemen', 'skirmishers'},
    'bow_drill': {'archers', 'archer_cavalry'},
    'shield_line': {'heavy_infantry'},
    'horse_drill': {'light_cavalry', 'heavy_cavalry', 'archer_cavalry'},
    'siege_equipment': {'siege_weapon'},
    'religious': set(),
}

# Siege-capable vehicles or mounted engines do not learn handheld archery.
SIEGE_EQUIPMENT_UNITS = {'rocket_carts', 'ballistrai', 'ballista_elephant'}
TOPIC_INCLUSIONS = {
    'religious': {'mulaththamun', 'warrior_monks'},
    'siege_equipment': SIEGE_EQUIPMENT_UNITS,
}
TOPIC_EXCLUSIONS = {'bow_drill': SIEGE_EQUIPMENT_UNITS}

REGIMENT_TOPICS = {
    unit: frozenset(
        topic for topic, categories in TOPIC_CATEGORIES.items()
        if (category in categories or unit in TOPIC_INCLUSIONS.get(topic, ()))
        and unit not in TOPIC_EXCLUSIONS.get(topic, ())
    )
    for unit, category, _, _, _, special, _, _ in REGIMENTS if not special
}
