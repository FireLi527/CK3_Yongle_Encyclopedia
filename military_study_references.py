"""Requests, letters, and authorization for studying another ruler's regiment."""

REFERENCE_LINK_FLAG = 'yongle_maa_reference_character_link'
REFERENCE_LINK_GUI = 'gui/shared/event_windows.gui'


def render_reference_link_gui(game):
    from textwrap import indent

    from script_patch import PatchContext
    native = (game / REFERENCE_LINK_GUI).read_text(encoding='utf-8-sig')
    marker = '\t\t\ttext_single = {\n\t\t\t\tlayoutpolicy_horizontal = expanding\n\t\t\t\tmargin = { 5 0 }\n\t\t\t\talwaystransparent = yes\n\n\t\t\t\ttext = "[EventOption.GetText]"'
    start = native.index(marker)
    end = native.index('\n\t\t\t}', start) + len('\n\t\t\t}')
    original = native[start:end]
    original_hidden = PatchContext(REFERENCE_LINK_GUI, 'military_reference_links').replace(
        original,
        'text_single = {',
        f"""text_single = {{\n\t\t\t\tvisible = "[Not(EventOption.HasFlag('{REFERENCE_LINK_FLAG}'))]" """.rstrip(),
        expected=1,
    )
    linked = f"""			hbox = {{
				layoutpolicy_horizontal = expanding
				ignoreinvisible = yes

{indent(original_hidden, chr(9))}

				hbox = {{
					visible = "[EventOption.HasFlag('{REFERENCE_LINK_FLAG}')]"
					layoutpolicy_horizontal = expanding
					margin = {{ 5 0 }}
					expand = {{}}
					text_single = {{
						text = "yongle_maa_send_reference_before"
						autoresize = yes
						alwaystransparent = yes
						default_format = "#high"
						align = center|nobaseline
					}}
					text_single = {{
						text = "[EventOption.GetText]"
						autoresize = yes
						default_format = "#high"
						align = center|nobaseline
					}}
					text_single = {{
						text = "yongle_maa_send_reference_after"
						autoresize = yes
						alwaystransparent = yes
						default_format = "#high"
						align = center|nobaseline
					}}
					expand = {{}}
				}}
			}}"""
    return PatchContext(REFERENCE_LINK_GUI, 'military_reference_links').replace(native, original, linked, expected=1)


SOURCE = 'yongle_maa_reference_source'
REQUEST = 'yongle_maa_reference_request'
UNIT = 'yongle_maa_reference_unit'
PERMIT = 'yongle_maa_reference_permit'
DESTINATION = 'yongle_maa_reference_destination'
AUTHORIZED_STUDY = 'yongle_maa_authorized_external_study'
LEGACY_TIER_PENALTY = 'yongle_maa_reference_tier_penalty'
REQUESTER = 'yongle_maa_requester'
LORD = 'yongle_maa_reference_lord'
SELECTED_UNIT = 'yongle_maa_reference_selected_unit'
CANDIDATES = 'yongle_maa_reference_candidates'
AVAILABLE = 'yongle_maa_reference_available_units'
BROWSE = 'yongle_maa.0009'
RANKED = 'yongle_maa_reference_ranked'
CHANCE = 'yongle_maa_reference_chance'


def reference_choice(unit, key):
    return f'''    option = {{
        name = {key}_name
        trigger = {{ yongle_maa_can_request_unit = {{ UNIT = {unit} }} }}
        hidden_effect = {{
            if = {{
                limit = {{ yongle_maa_can_request_unit = {{ UNIT = {unit} }} }}
                save_scope_value_as = {{ name = {SELECTED_UNIT} value = flag:{key} }}
                trigger_event = yongle_maa_reference.0005
            }}
        }}
    }}'''


def reference_menu_option():
    return f'''    option = {{
        name = yongle_maa_reference_browse
        hidden_effect = {{
            if = {{
                limit = {{ NOT = {{ has_variable = {REQUEST} }} }}
                yongle_maa_reference_index_units = yes
            }}
            trigger_event = {BROWSE}
        }}
    }}'''


PERMIT_USE_OPTION = '''    option = {
        name = yongle_maa_use_permission
        trigger = { yongle_maa_reference_can_plan = yes }
        yongle_maa_reference_open_planner = yes
    }'''


def permit_menu_options():
    return PERMIT_USE_OPTION + f'''
    option = {{
        name = yongle_maa_release_permission
        trigger = {{ has_variable = {PERMIT} }}
        hidden_effect = {{
            yongle_maa_reference_clear = yes
            yongle_maa_reference_index_units = yes
            trigger_event = {BROWSE}
        }}
    }}'''


def write_references(write, loc, units, activity, choice):
    units = tuple(units)
    ownership = '\n'.join(
        f'        AND = {{ $UNIT$ = flag:yongle_maa_{unit} any_maa_regiment = {{ is_maa_type = {unit} }} }}'
        for unit in units)
    write('common/scripted_triggers/yongle_maa_reference_triggers.txt', f'''
yongle_maa_reference_candidate = {{
    NOT = {{ yongle_is_archive_keeper_trigger = yes }}
    is_ai = yes
    is_alive = yes
    is_landed = yes
    this != $REQUESTER$
    NOT = {{ is_at_war_with = $REQUESTER$ }}
    OR = {{ is_vassal_or_below_of = $REQUESTER$ in_diplomatic_range = $REQUESTER$ }}
    custom_tooltip = {{
        text = yongle_maa_reference_controls_capital
        capital_province ?= {{ is_county_capital = yes county.holder = prev }}
    }}
}}
yongle_maa_reference_owns_unit = {{
    OR = {{
{ownership}
    }}
}}
yongle_maa_can_request_unit = {{
    NOT = {{ has_variable = {REQUEST} }}
    is_target_in_variable_list = {{ name = {AVAILABLE} target = flag:yongle_maa_$UNIT$ }}
    NOT = {{ any_maa_regiment = {{ is_maa_type = $UNIT$ }} }}
    yongle_maa_needs_study = {{ UNIT = $UNIT$ }}
}}
yongle_maa_reference_matches_selection = {{
    yongle_maa_reference_candidate = {{ REQUESTER = root }}
    yongle_maa_reference_owns_unit = {{ UNIT = scope:{SELECTED_UNIT} }}
    {CHANCE} > 0
}}
yongle_maa_has_legacy_reference_destination = {{
    trigger_if = {{
        limit = {{ exists = var:{REQUEST} }}
        var:{REQUEST} = {{ exists = capital_province }}
    }}
    trigger_else = {{ always = no }}
}}
yongle_maa_has_reference_destination = {{
    trigger_if = {{
        limit = {{ NOT = {{ exists = var:{DESTINATION} }} }}
        yongle_maa_has_legacy_reference_destination = yes
    }}
}}
yongle_maa_reference_can_plan = {{
    yongle_maa_can_plan = yes
    has_variable = {PERMIT}
    exists = var:{UNIT}
    yongle_maa_choice_needs_study = {{ CHOICE = var:{UNIT} }}
    yongle_maa_has_reference_destination = yes
}}
''', True)
    write('common/script_values/yongle_maa_reference_values.txt', f'''
{CHANCE} = {{
    value = 50
    if = {{
        limit = {{ exists = scope:{REQUESTER} }}
        add = "opinion(scope:{REQUESTER})"
        add = {{
            value = scope:{REQUESTER}.highest_held_title_tier
            subtract = highest_held_title_tier
            multiply = 5
        }}
        if = {{
            limit = {{ is_vassal_or_below_of = scope:{REQUESTER} }}
            add = 15
        }}
    }}
    min = 0
    max = 95
}}
''', True)
    index_units = '\n'.join(
        f'''            {'if' if index == 0 else 'else_if'} = {{
                limit = {{ is_maa_type = {unit} }}
                root = {{
                    if = {{
                        limit = {{ NOT = {{ is_target_in_variable_list = {{ name = {AVAILABLE} target = flag:yongle_maa_{unit} }} }} }}
                        add_to_variable_list = {{ name = {AVAILABLE} target = flag:yongle_maa_{unit} }}
                    }}
                }}
            }}'''
        for index, unit in enumerate(units))
    write('common/scripted_effects/yongle_maa_reference_effects.txt', f'''

yongle_maa_reference_index_units = {{
    save_scope_as = {REQUESTER}
    clear_variable_list = {AVAILABLE}
    clear_variable_list = {CANDIDATES}
    every_ruler = {{
        limit = {{ yongle_maa_reference_candidate = {{ REQUESTER = root }} {CHANCE} > 0 }}
        save_scope_as = yongle_maa_indexed_lord
        root = {{ add_to_variable_list = {{ name = {CANDIDATES} target = scope:yongle_maa_indexed_lord }} }}
        every_maa_regiment = {{
{index_units}
        }}
    }}
}}
yongle_maa_reference_clear = {{
    remove_variable = {REQUEST}
    remove_variable = {UNIT}
    remove_variable = {PERMIT}
    remove_variable = {DESTINATION}
}}
yongle_maa_reference_open_planner = {{
    if = {{
        limit = {{ yongle_maa_reference_can_plan = yes }}
        set_variable = {{ name = {choice} value = var:{UNIT} }}
        set_variable = {{ name = {SOURCE} value = yes }}
        if = {{
            limit = {{
                NOT = {{ exists = var:{DESTINATION} }}
                yongle_maa_has_legacy_reference_destination = yes
            }}
            set_variable = {{ name = {DESTINATION} value = var:{REQUEST}.capital_province }}
        }}
        open_view_data = {{ view = activity_list_detail_host_window data = activity_type:{activity} player = root }}
    }}
}}
''', True)
    save_candidates = []
    options = []
    for index in range(1, 5):
        slot = f'yongle_maa_reference_slot_{index}'
        save_candidates.append(f'''        save_scope_as = {slot}
        ordered_in_list = {{
            variable = {RANKED}
            order_by = {CHANCE}
            max = 1
            save_scope_as = {slot}
            root = {{ remove_list_variable = {{ name = {RANKED} target = scope:{slot} }} }}
        }}''')
        can_send = f'''NOT = {{ has_variable = {REQUEST} }}
            yongle_maa_choice_needs_study = {{ CHOICE = scope:{SELECTED_UNIT} }}
            scope:{slot} ?= {{ yongle_maa_reference_matches_selection = yes }}'''
        options.append(f'''    option = {{
        name = yongle_maa_send_reference_{index}
        add_internal_flag = {REFERENCE_LINK_FLAG}
        trigger = {{ {can_send} }}
        hidden_effect = {{
            if = {{
                limit = {{ {can_send} }}
                scope:{slot} = {{ save_scope_as = {LORD} }}
                set_variable = {{ name = {REQUEST} value = scope:{LORD} }}
                set_variable = {{ name = {UNIT} value = scope:{SELECTED_UNIT} }}
                trigger_event = {{ id = yongle_maa_reference.0002 days = 30 }}
            }}
        }}
    }}''')
        name_link = f'[{slot}.GetShortUIName]'
        loc(f'yongle_maa_send_reference_{index}', name_link, name_link)
    loc('yongle_maa_send_reference_before', '致信', 'Request military references from\u00a0')
    loc('yongle_maa_send_reference_after', '，求准入营观操', '\u00a0')
    write('events/yongle_maa_reference_events.txt', f'''namespace = yongle_maa_reference

yongle_maa_reference.0001 = {{
    type = character_event
    title = yongle_maa_reference_title
    desc = yongle_maa_reference_desc
    theme = learning
    left_portrait = root
    trigger = {{
        NOT = {{ has_variable = {REQUEST} }}
        exists = scope:{SELECTED_UNIT}
        scope:yongle_maa_reference_slot_1 ?= {{ yongle_maa_reference_matches_selection = yes }}
    }}
{chr(10).join(options)}
    option = {{ name = yongle_catalogue_back trigger_event = {BROWSE} }}
    option = {{ name = yongle_close }}
}}

yongle_maa_reference.0005 = {{
    hidden = yes
    trigger = {{
        NOT = {{ has_variable = {REQUEST} }}
        exists = scope:{SELECTED_UNIT}
        yongle_maa_choice_needs_study = {{ CHOICE = scope:{SELECTED_UNIT} }}
    }}
    immediate = {{
        save_scope_as = {REQUESTER}
        clear_variable_list = {RANKED}
        every_in_list = {{
            variable = {CANDIDATES}
            limit = {{ yongle_maa_reference_matches_selection = yes }}
            save_scope_as = yongle_maa_reference_matching_lord
            root = {{ add_to_variable_list = {{ name = {RANKED} target = scope:yongle_maa_reference_matching_lord }} }}
        }}
{chr(10).join(save_candidates)}
        clear_variable_list = {RANKED}
        if = {{
            limit = {{ scope:yongle_maa_reference_slot_1 ?= {{ yongle_maa_reference_matches_selection = yes }} }}
            trigger_event = yongle_maa_reference.0001
        }}
        else = {{
            remove_list_variable = {{ name = {AVAILABLE} target = scope:{SELECTED_UNIT} }}
            trigger_event = {BROWSE}
        }}
    }}
}}

yongle_maa_reference.0002 = {{
    hidden = yes
    trigger = {{
        is_alive = yes
        has_variable = {REQUEST}
        has_variable = {UNIT}
        NOT = {{ has_variable = {PERMIT} }}
    }}
    immediate = {{
        if = {{
            limit = {{ var:{REQUEST} ?= scope:{LORD} var:{UNIT} ?= scope:{SELECTED_UNIT} }}
            scope:{LORD} ?= {{
                if = {{
                    limit = {{
                        yongle_maa_reference_candidate = {{ REQUESTER = root }}
                        yongle_maa_reference_owns_unit = {{ UNIT = scope:{SELECTED_UNIT} }}
                    }}
                    random = {{
                        chance = {CHANCE}
                        root = {{
                            set_variable = {{ name = {DESTINATION} value = scope:{LORD}.capital_province }}
                            set_variable = {{ name = {PERMIT} value = yes }}
                        }}
                    }}
                }}
            }}
            if = {{
                limit = {{ has_variable = {PERMIT} }}
                trigger_event = yongle_maa_reference.0003
            }}
            else = {{
                yongle_maa_reference_clear = yes
                trigger_event = yongle_maa_reference.0004
            }}
        }}
        else_if = {{
            limit = {{ NOT = {{ exists = var:{REQUEST} }} }}
            yongle_maa_reference_clear = yes
        }}
    }}
}}

yongle_maa_reference.0003 = {{
    type = letter_event
    opening = yongle_maa_reference_reply_opening
    desc = yongle_maa_reference_accepted
    sender = scope:{LORD}
    option = {{
        name = yongle_maa_use_permission
        trigger = {{
            yongle_maa_reference_can_plan = yes
            var:{REQUEST} ?= scope:{LORD}
            var:{UNIT} ?= scope:{SELECTED_UNIT}
        }}
        yongle_maa_reference_open_planner = yes
    }}
    option = {{ name = yongle_maa_keep_permission }}
}}

yongle_maa_reference.0004 = {{
    type = letter_event
    opening = yongle_maa_reference_reply_opening
    desc = yongle_maa_reference_declined
    sender = scope:{LORD}
    option = {{ name = yongle_maa_reference_received }}
}}
''', True)
    loc('yongle_maa_reference_controls_capital', '协助领主实际控制自己的首府', 'The assisting ruler controls their own capital')
    loc('yongle_maa_reference_title', '请求军事参考', 'Request Military References')
    loc('yongle_maa_reference_desc', '这些领主麾下有我想考察的兵团，名单按他们可能同意的程度排序。发信后，约一个月便能等到答复。',
        'These rulers command the regiment I wish to study, ranked by how likely they are to agree. A reply should arrive in about a month.')
    loc('yongle_maa_reference_reply_opening', '致大典编撰者：', 'To the keeper of the Encyclopedia,')
    loc('yongle_maa_reference_accepted', '你可以来我的首府观摩这支兵团的操练。我会吩咐人接待你。',
        'You may visit my capital to observe the regiment at drill. I shall have you received.')
    loc('yongle_maa_reference_declined', '眼下我无法安排这次军事考察。', 'I cannot arrange this military study at present.')
    loc('yongle_maa_use_permission', '按准许信安排考察', 'Plan the authorized study')
    loc('yongle_maa_release_permission', '放弃这次考察许可', 'Set aside this permission')
    loc('yongle_maa_keep_permission', '先把准许信留着。', 'Keep the letter for later.')
    loc('yongle_maa_reference_received', '我知道了。', 'I understand.')
