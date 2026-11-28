"""Reduced, temporary fieldwork rewards inspired by native military traits."""

COMMANDER_STUDIES = {
    'logistician': ('icon = camp_positive supply_duration = 0.10', '随军粮秣', 'Field Supply Accounts'),
    'military_engineer': ('icon = martial_positive siege_phase_time = -0.03',
                          '攻城器械验校', 'Siege Engine Inspection'),
    'aggressive_attacker': ('icon = martial_positive enemy_hard_casualty_modifier = 0.03', '乘势进击', 'Following Through an Attack'),
    'unyielding_defender': ('icon = martial_positive hard_casualty_modifier = -0.03', '守住第二线', 'Holding the Second Line'),
    'forder': ('icon = camp_positive forder_xp_gain_mult = 0.15', '渡口水尺', 'Marks at the Ford'),
    'flexible_leader': ('icon = martial_positive enemy_terrain_advantage = -0.05', '临阵换队', 'Changing the Order of Battle'),
    'desert_warrior': ('icon = camp_positive drylands_advantage = 1 desert_advantage = 1 desert_mountains_advantage = 1 oasis_advantage = 1',
                       '旱路寻水', 'Water on the Dry Roads'),
    'jungle_stalker': ('icon = camp_positive jungle_advantage = 1 jungle_attrition_mult = -0.05', '密林相认', 'Recognition in the Jungle'),
    'reaver': ('icon = martial_positive raid_speed = 0.10', '劫掠行程', 'A Raider’s Timetable'),
    'reckless': ('icon = martial_mixed min_combat_roll = -1 max_combat_roll = 2', '趁隙一搏', 'A Gamble at the Breach'),
    'holy_warrior': ('icon = piety_positive tolerance_advantage_mod = 1', '祷词与誓约', 'Prayers and Oaths'),
    'open_terrain_expert': ('icon = camp_positive farmlands_advantage = 1 plains_advantage = 1 steppe_advantage = 1',
                            '开阔地列阵', 'Formations on Open Ground'),
    'rough_terrain_expert': ('icon = camp_positive hills_advantage = 1 mountains_advantage = 1 wetlands_advantage = 1',
                             '崎岖之地', 'Marching over Broken Ground'),
    'forest_fighter': ('icon = camp_positive forest_advantage = 1 taiga_advantage = 1', '林间传旗', 'Signals in the Woods'),
    'cautious_leader': ('icon = martial_mixed min_combat_roll = 1 max_combat_roll = -1', '先探后行', 'Reconnaissance First'),
    'organizer': ('icon = travel_speed_positive movement_speed = 0.03 retreat_losses = -0.03', '队伍次序', 'Order on the March'),
    'winter_soldier': ('icon = camp_positive winter_advantage = 1 winter_movement_speed = 0.03', '雪中点兵', 'Winter Muster'),
}

MARTIAL_LIFESTYLE_STUDIES = {
    'strategist': ('icon = martial_positive martial = 1', '迂回渡河的推演', 'Planning a River Diversion'),
    'overseer': ('icon = county_modifier_control_positive monthly_control_change_when_below_baseline_add = 0.10', '易手后的秩序', 'Order after Occupation'),
    'gallant': ('icon = prowess_positive prowess = 1 accolade_glory_gain_mult = 0.05', '众目下的骑士', 'A Knight before the Crowd'),
}

MILITARY_TRAIT_STUDIES = COMMANDER_STUDIES | MARTIAL_LIFESTYLE_STUDIES
