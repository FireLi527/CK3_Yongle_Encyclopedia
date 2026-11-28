"""Painted-world design data. Numbers are stored as integer twentieth-basis-points."""
from dataclasses import dataclass
import re
from script_sources import release_roots, effective_files
from script_blocks import blocks, top_scalar

CATEGORIES = ('wanghou', 'religion', 'heroes', 'scholars', 'wonders', 'rebels', 'ordinary', 'stewards', 'schemers')
NAMES = dict(zip(CATEGORIES, ('王侯', '宗教', '英杰', '贤才', '异人', '草莽', '众生', '治才', '谋士')))
EN_NAMES = dict(zip(CATEGORIES, ('Rulers', 'Clergy', 'Heroes', 'Scholars', 'Wonders', 'Rebels', 'Mortals', 'Administrators', 'Schemers')))
ICONS = ('prestige_positive', 'piety_positive', 'martial_positive', 'learning_positive', 'stress_positive', 'martial_positive', 'stewardship_positive', 'intrigue_positive')
BITS = 24

# These native formats retain fractional percentages; all other reward
# fields use decimals=0. Advantage is measured in points, not percent.
DECIMAL_REWARD_FIELDS = frozenset({
    'men_at_arms_maintenance', 'army_maintenance_mult',
    'prosperity_growth_factor', 'monthly_province_size_change_when_below_baseline_mult',
    'owned_hostile_scheme_success_chance_add', 'enemy_hostile_scheme_success_chance_add',
})
LEGACY_REWARD_UNITS = (3, 4, 5, 15, 20, 25)
INTEGER_REWARD_UPGRADE = {3: 50, 4: 50, 5: 50, 15: 50, 20: 100, 25: 150}
NOTIFICATION_REWARD_UNITS = LEGACY_REWARD_UNITS + (50, 100, 150)
FOOD_SUPPLY_ROLL_UNITS = {**INTEGER_REWARD_UPGRADE, 15: 150, 20: 300, 25: 450}


def integer_reward(reward):
    return reward.field not in DECIMAL_REWARD_FIELDS


def reward_roll_map(reward):
    if reward.field == 'food_supply_mult':
        return FOOD_SUPPLY_ROLL_UNITS
    return INTEGER_REWARD_UPGRADE if integer_reward(reward) else {}


def notification_reward_units(reward):
    # Keep all published display values, then add any new roll values.
    return tuple(sorted(set(NOTIFICATION_REWARD_UNITS) | set(reward_roll_map(reward).values())))


def awarded_units(raw, reward, diminished=False):
    rolled = raw // 5 if diminished else raw
    return reward_roll_map(reward).get(rolled, rolled)


@dataclass(frozen=True)
class Reward:
    field: str
    zh: str
    en: str
    sign: int = 1
    points: bool = False

POOLS = {
    'wanghou': [
        Reward('monthly_prestige_gain_mult', '威望获取', 'Prestige gain'),
        Reward('legitimacy_gain_mult', '正统性获取', 'Legitimacy gain'),
        Reward('monthly_dynasty_prestige_mult', '宗族威望获取', 'Renown gain'),
        Reward('vassal_tax_contribution_mult', '封臣税收贡献', 'Vassal taxes'),
        Reward('vassal_levy_contribution_mult', '封臣征召兵贡献', 'Vassal levies'),
    ],
    'religion': [
        Reward('monthly_piety_gain_mult', '虔诚获取', 'Piety gain'),
        Reward('theocracy_government_tax_contribution_mult', '神权封臣税收贡献', 'Theocratic vassal taxes'),
        Reward('theocracy_government_levy_contribution_mult', '神权封臣征召兵贡献', 'Theocratic vassal levies'),
        Reward('tolerance_advantage_mod', '对敌对信仰的战斗优势', 'Advantage against hostile faiths', points=True),
        Reward('stress_loss_mult', '压力减少效果', 'Stress loss'),
    ],
    'heroes': [
        Reward('knight_effectiveness_mult', '骑士效率', 'Knight effectiveness'),
        Reward('men_at_arms_maintenance', '兵士维护费', 'Men-at-arms maintenance', -1),
        Reward('men_at_arms_recruitment_cost', '兵士招募费用', 'Men-at-arms recruitment cost', -1),
        Reward('army_damage_mult', '军队伤害', 'Army damage'),
        Reward('army_toughness_mult', '军队坚韧', 'Army toughness'),
    ],
    'scholars': [
        Reward('monthly_lifestyle_xp_gain_mult', '生活方式经验获取', 'Lifestyle experience'),
        Reward('build_gold_cost', '建造费用', 'Construction cost', -1),
        Reward('build_speed', '建造时间', 'Construction time', -1),
        Reward('prosperity_growth_factor', '繁荣度增长', 'Prosperity growth'),
        Reward('cultural_head_fascination_mult', '文化领袖的偏好进度', 'Cultural fascination progress'),
    ],
    'wonders': [
        Reward('stress_gain_mult', '压力增长', 'Stress gain', -1),
        Reward('stress_loss_mult', '压力减少效果', 'Stress loss'),
        Reward('fertility', '生育力', 'Fertility'),
        Reward('dread_gain_mult', '恐怖值获取', 'Dread gain'),
        Reward('dread_decay_mult', '恐怖值衰减', 'Dread decay', -1),
    ],
    'rebels': [
        Reward('levy_size', '征召兵规模', 'Levy size'),
        Reward('levy_reinforcement_rate', '征召兵补员速度', 'Levy reinforcement'),
        Reward('army_maintenance_mult', '军队维护费', 'Army maintenance', -1),
        Reward('hostile_county_attrition', '敌对伯爵领损耗', 'Hostile county attrition', -1),
        Reward('revolting_siege_morale_loss_mult', '针对叛乱的攻城进度', 'Siege progress against revolts'),
    ],
    'stewards': [
        Reward('popular_opinion_add', '民众好感度基准值', 'Baseline popular opinion', points=True),
        Reward('food_supply_mult', '食物供应', 'Food supply'),
        Reward('monthly_income_from_trade_mult', '每月贸易收入', 'Monthly trade income'),
        Reward('trade_competitiveness_mult', '贸易竞争力', 'Trade competitiveness'),
        Reward('trade_capacity_mult', '贸易容量', 'Trade capacity'),
        Reward('trade_category_all_production_mult', '贸易商品产量', 'Trade goods production'),
        Reward('monthly_province_size_change_when_below_baseline_mult', '聚居地规模增长', 'Settlement size growth'),
    ],
    'schemers': [
        Reward('owned_hostile_scheme_success_chance_add', '敌对计谋成功率', 'Hostile scheme success chance', points=True),
        Reward('owned_hostile_scheme_success_chance_max_add', '敌对计谋成功率上限', 'Hostile scheme success chance cap', points=True),
        Reward('owned_scheme_secrecy_add', '计谋隐密', 'Scheme secrecy', points=True),
        Reward('hostile_scheme_phase_duration_add', '敌对计谋阶段天数', 'Hostile scheme phase duration', -1, points=True),
        Reward('enemy_hostile_scheme_success_chance_add', '敌方敌对计谋成功率', 'Enemy hostile scheme success chance', -1, points=True),
    ],
}

STEWARD_BONUS_FIELDS = frozenset({'trade_competitiveness_mult', 'trade_capacity_mult'})
STEWARD_AWARD_LIMIT = 3

CATEGORY_IDS = {cat: number for number, cat in enumerate(CATEGORIES, 1)}
REWARD_CATEGORY_IDS = {cat: CATEGORY_IDS[cat] for cat in POOLS}
NEW_CATEGORIES = ('stewards', 'schemers')
PEOPLE_PAGES = {
    2: CATEGORIES[:3],
    4: CATEGORIES[3:5],
    5: CATEGORIES[5:7],
    6: NEW_CATEGORIES,
}

# Each axis qualifies through its matching education or numeric ability.
ABILITY_TIERS = (30, 40, 50)
QUALITY_THRESHOLDS = (15, 20, 25, 30, 40)


def trait_data(game, mod):
    result = {}
    for _, path in sorted(effective_files(release_roots(game, mod), 'common/traits').items()):
        text = path.read_text(encoding='utf-8-sig')
        for name, _, a, b in blocks(text):
            body = text[a + 1:b - 1]
            inherited = re.search(r'(?m)^\s*inherit_chance\s*=\s*([\d.]+)', body)
            result[name] = {
                'genetic': top_scalar(body, 'genetic') == 'yes' or bool(inherited and float(inherited[1]) > 0),
                'level': int(top_scalar(body, 'level') or 1),
                'category': top_scalar(body, 'category'),
            }
    return result


def any_traits(names, traits):
    found = [f'has_trait = {name}' for name in names if name in traits]
    return 'OR = { ' + ' '.join(found) + ' }' if found else 'always = no'


def qualification_rules(traits):
    def ability_rules(axes, extra=None):
        rules = {}
        for tier, threshold in enumerate(ABILITY_TIERS, 1):
            terms = [f'{axis} >= {threshold}' for axis in axes]
            terms.append(any_traits([f'education_{axis}_{tier + 2}' for axis in axes], traits))
            if extra:
                terms.append(extra[tier])
            rules[tier] = 'OR = { ' + ' '.join(terms) + ' }'
        return rules
    physician = 'has_trait_xp = { trait = lifestyle_physician value >= 100 }'
    blademaster = 'has_trait_xp = { trait = lifestyle_blademaster value >= 100 }'
    mystic = 'has_trait_xp = { trait = lifestyle_mystic value >= 100 }'
    mid_heroes = any_traits(('strategist', 'overseer', 'gallant', 'viking', 'varangian', 'shieldmaiden', 'order_member'), traits)
    high_heroes = any_traits(('conqueror', 'legend', 'greatest_of_khans'), traits)
    return {
        'wanghou': {
            1: 'highest_held_title_tier >= tier_duchy',
            2: 'highest_held_title_tier >= tier_kingdom',
            3: 'highest_held_title_tier >= tier_empire',
        },
        'religion': {
            1: 'government_has_flag = government_is_theocracy highest_held_title_tier >= tier_duchy',
            2: 'government_has_flag = government_is_theocracy highest_held_title_tier >= tier_kingdom',
            3: 'any_held_title = { is_head_of_faith = yes }',
        },
        'heroes': {
            1: 'OR = { martial >= 30 prowess >= 40 has_trait = education_martial_3 }',
            2: f'OR = {{ martial >= 40 prowess >= 55 has_trait = education_martial_4 {mid_heroes} {blademaster} primary_title ?= {{ is_holy_order = yes }} }}',
            3: f'OR = {{ martial >= 50 prowess >= 70 has_trait = education_martial_5 {high_heroes} }}',
        },
        'scholars': ability_rules(('diplomacy', 'learning'), {
            1: 'merit_level >= 3',
            2: f'{physician} merit_level >= 5',
            3: 'merit_level >= 7',
        }),
        'stewards': ability_rules(('stewardship',)),
        'schemers': ability_rules(('intrigue',)),
        'wonders': {
            1: 'yongle_world_genetic_count >= 1',
            2: f'OR = {{ yongle_world_genetic_level_2_trigger = yes has_trait = pure_blooded yongle_world_genetic_count >= 2 {mystic} }}',
            3: 'OR = { yongle_world_genetic_level_3_trigger = yes yongle_world_genetic_count >= 3 has_trait = immortal }',
        },
        'rebels': {
            1: 'OR = { has_trait = peasant_leader has_character_flag = yongle_world_rebel_leader any_character_war = { primary_attacker = prev OR = { is_civil_war = yes using_civil_war_cb_trigger = yes } } }',
            2: 'OR = { has_trait = populist_leader has_trait_xp = { trait = peasant_leader value >= 66 } }',
            3: 'OR = { has_trait_xp = { trait = peasant_leader value >= 100 } has_character_flag = successful_nomad_revolt_leader has_character_flag = yongle_world_successful_rebel }',
        },
    }


def bit_value(units, bit):
    return (units // (1 << bit)) % 2


def roll_distribution(quality):
    p = (80, 65, 50, 35, 20, 10)[quality] / 100
    q = (40, 30, 20, 15, 10, 5)[quality] / 100
    return {25: 1 - p, 20: p * (1 - q), 15: p * q}


# Same labels and concept links as the native modifier tooltip where available.
def reward_line(cat, reward, expression):
    special = {
        'theocracy_government_tax_contribution_mult': ('神权[vassal|E]税收贡献', 'Theocratic [vassal|E] taxes'),
        'theocracy_government_levy_contribution_mult': ('神权[vassal|E]征召兵贡献', 'Theocratic [vassal|E] levies'),
        'tolerance_advantage_mod': ('对敌对[faith|E]的[advantage|E]', '[advantage|E] against hostile [faith|E]s'),
        'build_gold_cost': ('[building|E]建造花费', '[building|E] construction cost'),
        'build_speed': ('[building|E]建造时间', '[building|E] construction time'),
        'prosperity_growth_factor': ('$MOD_MONTHLY_PROSPERITY_GROWTH_FACTOR$', '$MOD_MONTHLY_PROSPERITY_GROWTH_FACTOR$'),
        'cultural_head_fascination_mult': ('$MOD_CULTURAL_FASCINATION_INNOVATION_MULT$', '$MOD_CULTURAL_FASCINATION_INNOVATION_MULT$'),
        'trade_category_all_production_mult': ('$trade_category_all_production_mult$',) * 2,
        'owned_hostile_scheme_success_chance_add': ('$MOD_OWNED_HOSTILE_SCHEME_SUCCESS_ADD$',) * 2,
        'owned_hostile_scheme_success_chance_max_add': ('$MOD_OWNED_HOSTILE_SCHEME_SUCCESS_MAX_ADD$',) * 2,
        'enemy_hostile_scheme_success_chance_add': ('$MOD_ENEMY_HOSTILE_SCHEME_SUCCESS_ADD$',) * 2,
    }
    labels = special.get(reward.field, ('$MOD_' + reward.field.upper() + '$',) * 2)
    icons = {'wanghou': 'prestige_icon', 'religion': 'piety_icon', 'heroes': 'skill_martial_icon', 'scholars': 'skill_learning_icon', 'wonders': 'stress_icon', 'rebels': 'soldier_icon',
             'stewards': 'skill_stewardship_icon', 'schemers': 'skill_intrigue_icon'}
    icon = icons[cat]
    if 'maintenance' in reward.field or 'cost' in reward.field or 'tax' in reward.field:
        icon = 'gold_icon'
    elif 'stress' in reward.field:
        icon = 'stress_icon'
    elif 'dynasty_prestige' in reward.field:
        icon = 'dynasty_prestige_icon'
    elif 'legitimacy' in reward.field:
        icon = 'legitimacy_icon'
    sign = '−' if reward.sign < 0 else '+'
    unit = '' if reward.points else '%'
    return tuple(f'{label}：@{icon}! #P {sign}{expression}{unit}#!' for label in labels)
