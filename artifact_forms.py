"""Single-copy court book / personal trinket conversion decisions."""
from script_patch import PatchContext



def write_artifact_forms(write, zh, en):
    # Fixed-content types intentionally have no random book_subject features.
    # Native book generation requires a crafting context; this unique book does not.
    write('common/artifacts/types/yongle_types.txt', '''
yongle_personal_book = { slot = miscellaneous can_reforge = no }
yongle_court_book = { slot = book can_reforge = no }
yongle_estate_book = { slot = library can_reforge = no }
''', True)
    effects = ''
    decisions = ''
    for form, artifact_type, source_filter in (
        ('personal', 'yongle_personal_book', 'NOT = { artifact_type = yongle_personal_book }'),
        ('court', 'yongle_court_book', 'NOT = { artifact_type = yongle_court_book }'),
        ('estate', 'yongle_estate_book', 'NOT = { artifact_type = yongle_estate_book }'),
    ):
        location_guard = ('has_royal_court = yes' if form == 'court' else
                          'exists = domicile domicile ?= { is_domicile_type = merchant_company }' if form == 'estate' else '')
        effects += f'''
yongle_to_{form}_effect = {{
    clear_saved_scope = yongle_form_source
    random_character_artifact = {{
        limit = {{ has_variable = yongle_is_encyclopedia {source_filter} }}
        save_scope_as = yongle_form_source
    }}
    if = {{
        limit = {{ exists = scope:yongle_form_source {location_guard} }}
        clear_saved_scope = yongle_current
        create_artifact = {{
            name = yongle_name
            description = yongle_desc
            type = {artifact_type}
            visuals = yongle_visuals
            rarity = illustrious
            modifier = yongle_empty_modifier
            wealth = 100
            quality = 100
            template = general_unique_template
            save_scope_as = yongle_current
        }}
        if = {{
            limit = {{
                exists = scope:yongle_current
                any_character_artifact = {{ this = scope:yongle_current artifact_type = {artifact_type} }}
            }}
            scope:yongle_current = {{
                # Replace, rather than accumulate, the source's complete list.
                clear_artifact_modifiers = yes
                copy_artifact_modifiers = scope:yongle_form_source
                set_variable = {{ name = yongle_is_encyclopedia value = yes }}
                # Both forms share the same migration version. Opening the
                # reader must not migrate the personal form back into a book.
                set_variable = {{ name = yongle_book_version value = 2 }}
                set_variable = {{ name = yongle_consumed_count value = 0 }}
                if = {{
                    limit = {{ scope:yongle_form_source = {{ has_variable = yongle_consumed_count }} }}
                    set_variable = {{ name = yongle_consumed_count value = scope:yongle_form_source.var:yongle_consumed_count }}
                }}
                set_variable = {{ name = artifact_prevent_transfer value = yes }}
                set_should_decay = no
            }}
            # Update the reader before deleting the old physical artifact.
            set_variable = {{ name = yongle_display_book value = scope:yongle_current }}
            destroy_owned_artifact = scope:yongle_form_source
        }}
    }}
}}
'''
        decisions += f'''
yongle_to_{form}_decision = {{
    picture = {{ reference = "gfx/interface/illustrations/decisions/decision_smith.dds" }}
    desc = yongle_to_{form}_decision_desc
    selection_tooltip = yongle_to_{form}_decision_tooltip
    confirm_text = yongle_to_{form}_decision_confirm
    is_shown = {{
        is_ai = no
        is_alive = yes
        {location_guard}
        any_character_artifact = {{ has_variable = yongle_is_encyclopedia {source_filter} }}
    }}
    is_valid = {{ always = yes }}
    effect = {{
        hidden_effect = {{ yongle_to_{form}_effect = yes }}
        custom_tooltip = yongle_to_{form}_decision_done
    }}
    ai_check_interval = 0
}}
'''
    write('common/scripted_effects/yongle_form_effects.txt', effects, True)
    write('common/decisions/yongle_form_decisions.txt', decisions, True)
    write('common/customizable_localization/yongle_form_location.txt', '''
yongle_form_location = {
    type = artifact
    text = {
        trigger = { OR = { artifact_type = book artifact_type = yongle_court_book } }
        localization_key = yongle_form_court_location
    }
    text = {
        trigger = { artifact_type = yongle_estate_book }
        localization_key = yongle_form_estate_location
    }
    text = { localization_key = yongle_form_personal_location }
}
''', True)
    zh.update({
        'artifact_yongle_personal_book': '永乐大典（随身）',
        'artifact_yongle_court_book': '永乐大典（宫廷）',
        'artifact_yongle_estate_book': '永乐大典（商馆）',
        'artifact_type_yongle_personal_book': '饰品',
        'artifact_type_yongle_court_book': '书籍',
        'artifact_type_yongle_estate_book': '书库藏书',
        'yongle_personal_book': '饰品',
        'yongle_court_book': '书籍',
        'yongle_estate_book': '书库藏书',
        'yongle_to_estate_decision': '将永乐大典放入商馆书库',
        'yongle_to_estate_decision_desc': '将《永乐大典》改为商馆书库宝物。保留全部收录记录与修正，转换后需在商馆中陈设。',
        'yongle_to_estate_decision_tooltip': '改为商馆书库宝物',
        'yongle_to_estate_decision_confirm': '改为商馆书籍',
        'yongle_to_estate_decision_done': '《永乐大典》已改为商馆书籍。',
        'yongle_form_estate_location': '商馆宝物 → 书库',
        'yongle_to_personal_decision': '永乐大典：改为随身宝物',
        'yongle_to_personal_decision_desc': '将《永乐大典》改为随身饰品。',
        'yongle_to_personal_decision_tooltip': '改为随身宝物',
        'yongle_to_personal_decision_confirm': '改为随身宝物',
        'yongle_to_personal_decision_done': '《永乐大典》已改为随身饰品。',
        'yongle_to_court_decision': '永乐大典：改为宫廷书籍',
        'yongle_to_court_decision_desc': '将《永乐大典》改为宫廷书籍。',
        'yongle_to_court_decision_tooltip': '改为宫廷书籍',
        'yongle_to_court_decision_confirm': '改为宫廷书籍',
        'yongle_to_court_decision_done': '《永乐大典》已改为宫廷书籍。',
        'yongle_form_court_location': '朝廷宝物 → 书籍',
        'yongle_form_personal_location': '随身宝物 → 饰品',
    })
    en.update({
        'artifact_yongle_personal_book': 'Yongle Encyclopedia (Trinket)',
        'artifact_yongle_court_book': 'Yongle Encyclopedia (Court)',
        'artifact_yongle_estate_book': 'Yongle Encyclopedia (Merchant Library)',
        'artifact_type_yongle_personal_book': 'trinket',
        'artifact_type_yongle_court_book': 'book',
        'artifact_type_yongle_estate_book': 'library book',
        'yongle_personal_book': 'Trinket',
        'yongle_court_book': 'Book',
        'yongle_estate_book': 'Library Book',
        'yongle_to_estate_decision': 'Display the Encyclopedia in the Merchant Library',
        'yongle_to_estate_decision_desc': 'Convert the Encyclopedia into a merchant library artifact, preserving all records and modifiers. Place it in your merchant domicile after conversion.',
        'yongle_to_estate_decision_tooltip': 'Convert into a merchant library artifact',
        'yongle_to_estate_decision_confirm': 'Convert into a Library Book',
        'yongle_to_estate_decision_done': 'The Encyclopedia is now a merchant library book.',
        'yongle_form_estate_location': 'Merchant Domicile → Library',
        'yongle_to_personal_decision': 'Yongle Encyclopedia: Make Personal Trinket',
        'yongle_to_personal_decision_desc': 'Convert the Encyclopedia into a personal trinket.',
        'yongle_to_personal_decision_tooltip': 'Make a personal trinket',
        'yongle_to_personal_decision_confirm': 'Make Personal Trinket',
        'yongle_to_personal_decision_done': 'The Encyclopedia is now a personal trinket.',
        'yongle_to_court_decision': 'Yongle Encyclopedia: Make Court Book',
        'yongle_to_court_decision_desc': 'Convert the Encyclopedia into a court book.',
        'yongle_to_court_decision_tooltip': 'Make a court book',
        'yongle_to_court_decision_confirm': 'Make Court Book',
        'yongle_to_court_decision_done': 'The Encyclopedia is now a court book.',
        'yongle_form_court_location': 'Court Artifacts → Books',
        'yongle_form_personal_location': 'Personal Artifacts → Trinkets',
    })
    zh['yongle_view_count'] = PatchContext('localization/simp_chinese: yongle_view_count', 'artifact_forms.patch').replace(zh['yongle_view_count'], '位置：宝物栏左下角“朝廷” → 宫廷书籍', "位置：[Artifact.Custom('yongle_form_location')]", expected=1)
    en['yongle_view_count'] = PatchContext('localization/english: yongle_view_count', 'artifact_forms.patch').replace(en['yongle_view_count'], 'Location: Inventory → Court Artifacts → Books', "Location: [Artifact.Custom('yongle_form_location')]", expected=1)
