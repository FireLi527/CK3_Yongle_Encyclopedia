"""Painted knight presentation; no change to military or ledger mechanics."""
import shutil
import struct
from script_patch import PatchContext
from script_blocks import body


NICKNAME = 'yongle_painted_knight_nickname'
ICON = 'gfx/interface/icons/traits/yongle_painted_knight_trait.dds'


def write_knight_identity(write, root, mod, zh, en):
    from localization_layout import LAYOUT

    def edit(relative, old, new):
        path = mod / relative
        write(relative, PatchContext(relative, 'knight_identity').once(path.read_text(encoding='utf-8-sig'), old, new), True)

    write('common/nicknames/yongle_knights.txt', NICKNAME + ' = { is_prefix = yes }', True)
    edit('common/traits/yongle_painted_knight.txt',
         '    icon = \"gfx/interface/icons/traits/brave.dds\"\n', '')
    # Only the avatar receives the nickname. Preserve the dead source's name.
    edit('common/scripted_effects/yongle_knights.txt',
         'change_first_name = { template_character = scope:yongle_world_knight_source }',
         'change_first_name = { template_character = scope:yongle_world_knight_source }\n'
         '                        give_nickname = ' + NICKNAME)
    # Reuse the existing guarded monthly callback for already-deployed avatars.
    # No global character iteration, extra event or save migration is needed.
    edit('events/yongle_knights.txt',
         'limit = { yongle_world_knight_has_valid_host_trigger = yes }',
         'limit = { yongle_world_knight_has_valid_host_trigger = yes }\n'
         '            if = { limit = { NOT = { has_nickname = ' + NICKNAME + ' } } give_nickname = ' + NICKNAME + ' }')
    target = mod / ICON
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(root / 'assets/yongle_painted_knight.dds', target)
    legacy = mod / 'gfx/interface/icons/traits/yongle_painted_knight.dds'
    if legacy.exists():
        assert legacy.read_bytes() == target.read_bytes(), 'Refuse removal of modified legacy icon'
        legacy.unlink()
    entries = {
        NICKNAME: ('画中骑士', 'Painted Knight'),
        NICKNAME + '_desc': ('奉持书者之命，从画中世界出征的骑士化身。', 'A knightly avatar summoned from the painted world to serve the keeper of the Encyclopedia.'),
    }
    for key, (chinese, english) in entries.items():
        zh[key], en[key] = chinese, english
    for _, groups in LAYOUT:
        if any('trait_yongle_painted_knight_trait' in keys.split() for _, keys in groups):
            groups.append(('统一前缀称号', ' '.join(entries)))
            break
    else:
        raise AssertionError('Missing painted knight localization section')


def check_knight_identity(mod):
    read = lambda relative: (mod / relative).read_text(encoding='utf-8-sig')
    assert read('common/nicknames/yongle_knights.txt').strip() == NICKNAME + ' = { is_prefix = yes }'
    trait = read('common/traits/yongle_painted_knight.txt')
    from script_blocks import blocks
    key = next(blocks(trait))[0]
    assert ICON == f'gfx/interface/icons/traits/{key}.dds'
    assert 'icon =' not in trait and 'brave.dds' not in trait
    assert not (mod / 'gfx/interface/icons/traits/yongle_painted_knight.dds').exists()
    effects = read('common/scripted_effects/yongle_knights.txt')
    assert effects.count('give_nickname = ' + NICKNAME) == 1
    summon = body(effects, 'yongle_world_summon_knights_effect')
    assert summon.index('after_creation = {') < summon.index('give_nickname = ' + NICKNAME)
    assert 'change_first_name = { template_character = scope:yongle_world_knight_source }' in summon
    event = body(read('events/yongle_knights.txt'), 'yongle_knights.0001')
    assert 'has_trait = yongle_painted_knight_trait' in event
    assert event.index('yongle_world_knight_has_valid_host_trigger = yes') < event.index('give_nickname = ' + NICKNAME)
    data = (mod / ICON).read_bytes()
    assert data[:4] == b'DDS ' and struct.unpack_from('<II', data, 12) == (120, 120)
    assert data[84:88] == b'DXT5', 'Expected alpha-capable BC3/DXT5 DDS'
    return {'nickname': NICKNAME, 'old_avatars': 'existing guarded 30-day callback', 'icon': '120x120 BC3/DXT5 with alpha'}
