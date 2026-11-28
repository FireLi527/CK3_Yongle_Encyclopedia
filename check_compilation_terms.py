"""Verify the generated compiler schedule and shared commission fee."""
import re
from script_blocks import body, scalar_fields, top_scalar


def check_compilation_terms(mod, block):
    def read(path):
        return (mod / path).read_text(encoding='utf-8-sig')

    values = read('common/script_values/yongle_research_values.txt')
    base = body(values, 'yongle_compile_base_days')
    rarities = dict(re.findall(r'rarity = (\w+) \} \} value = (\d+)', base))
    base_days = [int(top_scalar(base, 'value'))] + [
        int(rarities[rarity]) for rarity in ('masterwork', 'famed', 'illustrious')
    ]
    assert base_days == [7, 30, 120, 240]

    percent = body(values, 'yongle_compile_remaining_percent')
    _, _, guard = block(percent, 'if')
    assert 'limit = { exists = scope:yongle_compiler }' in guard
    discount = body(guard, 'subtract')
    assert ('value', 'scope:yongle_compiler.learning') in [(key, value) for key, _, _, value in scalar_fields(discount)]
    threshold, lower, rate, cap = (int(top_scalar(discount, key))
                                   for key in ('subtract', 'min', 'multiply', 'max'))
    initial = int(top_scalar(percent, 'value'))
    assert (initial, threshold, lower, rate, cap) == (100, 10, 0, 3, 50)
    duration = body(values, 'yongle_calculate_compilation_days')
    assert top_scalar(duration, 'value') == 'yongle_compile_base_days'
    assert top_scalar(duration, 'multiply') == 'yongle_compile_remaining_percent'
    assert top_scalar(duration, 'divide') == '100'
    assert top_scalar(duration, 'ceiling') == 'yes'
    for learning, expected in (
        (0, [7, 30, 120, 240]), (10, [7, 30, 120, 240]),
        (11, [7, 30, 117, 233]), (20, [5, 21, 84, 168]),
        (26, [4, 16, 63, 125]), (27, [4, 15, 60, 120]),
        (60, [4, 15, 60, 120]),
    ):
        remaining = initial - min(cap, max(lower, learning - threshold) * rate)
        actual = [(days * remaining + 99) // 100 for days in base_days]
        assert actual == expected, (learning, actual)

    effects = read('common/scripted_effects/yongle_research_effects.txt')
    start = body(effects, 'yongle_start_compilation_effect')
    snapshot = 'name = yongle_compile_scheduled_days value = yongle_calculate_compilation_days'
    assert start.count(snapshot) == 1
    assert start.index('save_scope_as = yongle_compiler') < start.index(snapshot)
    for template in (
        'modifier = yongle_scholarly_exhaustion days = yongle_compile_duration_days',
        'name = yongle_compile_due value = yes days = yongle_compile_duration_days',
        'id = yongle_research.0040 days = yongle_compile_duration_days',
        'flag = yongle_research_busy days = yongle_compile_busy_days',
    ):
        assert start.count(template) == 1 and start.index(snapshot) < start.index(template)
    assert body(values, 'yongle_compile_duration_days').strip() == 'value = scope:yongle_compile_scheduled_days'
    assert body(values, 'yongle_compile_busy_days').strip() == 'value = yongle_compile_duration_days add = 30'
    assert top_scalar(body(values, 'yongle_helper_fee'), 'value') == '20'
    affirm = body(read('common/scripted_triggers/yongle_research_triggers.txt'),
                  'yongle_can_finish_research_trigger')
    assert 'gold >= yongle_helper_fee' in affirm
    pay = body(effects, 'yongle_pay_and_record_effect')
    assert pay.count('pay_short_term_gold = { target = scope:yongle_scholar gold = yongle_helper_fee }') == 1
    assert pay.index('yongle_can_finish_research_trigger = yes') < pay.index('pay_short_term_gold')
    auto = read('common/scripted_effects/yongle_auto_effects.txt')
    assert 'gold < yongle_helper_fee' in auto
