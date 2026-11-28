"""Florin artifact-form and modifier migration regressions."""
import re
from itertools import product
from localization_safety import parse_mod_language
from script_blocks import blocks
from world_rules import POOLS, DECIMAL_REWARD_FIELDS

FORMS = {'personal': ('yongle_personal_book', 'miscellaneous'),
         'court': ('yongle_court_book', 'book'),
         'estate': ('yongle_estate_book', 'library')}

def check_florin(mod, game, block):
    read = lambda p: (mod / p).read_text(encoding='utf-8-sig')
    types = read('common/artifacts/types/yongle_types.txt')
    forms = read('common/scripted_effects/yongle_form_effects.txt')
    decisions = read('common/decisions/yongle_form_decisions.txt')
    localization = {language: parse_mod_language(mod, language) for language in ('simp_chinese', 'english')}
    for form, (kind, slot) in FORMS.items():
        _, _, definition = block(types, kind)
        assert re.search(r'\bslot\s*=\s*'+slot+r'\b', definition)
        assert 'features' not in definition
        for language, entries in localization.items():
            assert 'artifact_' + kind in entries, (language, kind)
        _, _, body = block(forms, 'yongle_to_'+form+'_effect')
        assert 'NOT = { artifact_type = '+kind+' }' in body
        assert body.count('create_artifact = {') == 1
        assert body.count('copy_artifact_modifiers = scope:yongle_form_source') == 1
        assert body.count('destroy_owned_artifact = scope:yongle_form_source') == 1
        for effect in ['yongle_catalogue_copy_effect', 'yongle_world_copy_book_effect']:
            assert body.index(effect+' = yes') < body.index('destroy_owned_artifact')
        assert 'is_equipped' not in body and 'add_artifact_modifier' not in body
        _, _, decision = block(decisions, 'yongle_to_'+form+'_decision')
        guard = {'personal':'', 'court':'has_royal_court = yes',
                 'estate':'exists = domicile domicile ?= { is_domicile_type = merchant_company }'}[form]
        assert guard in body and guard in decision
    assert not (mod/'common/artifacts/slots').exists(), 'Do not unlock native slots'
    native_slot = (game/'common/artifacts/slots/00_default.txt').read_text(encoding='utf-8-sig')
    _, _, library = block(native_slot,'library_1')
    assert 'merchant_company' in library and '"library"' in library
    assert 'type = yongle_court_book' in read('common/scripted_effects/yongle_effects.txt')
    assert 'type = yongle_court_book' in read('common/scripted_effects/yongle_world_display_effects.txt')
    assert POOLS['scholars'][3].field == 'prosperity_growth_factor'
    assert 'prosperity_growth_factor' in DECIMAL_REWARD_FIELDS
    for p in mod.rglob('*.txt'):
        if 'yongle' not in p.name: continue
        assert not re.search(r'\b(?:development_growth_factor|county_opinion|county_holder_opinion)\s*=',p.read_text(encoding='utf-8-sig')),p
    return {'form_types':3,'directed_conversions':sum(a!=b for a,b in product(FORMS,repeat=2)),
            'native_slot_overrides':0,'modifier_migration':'scholars_3; same units and fractional precision',
            'runtime_pending':['merchant placement and effect application','repeated form switching with deployed host']}
