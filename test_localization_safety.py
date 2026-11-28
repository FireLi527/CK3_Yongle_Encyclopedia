import json
from pathlib import Path
import tempfile
import unittest
from localization_safety import localization_hash, apply_localization_safety, parse_language, load_user_overrides


class LocalizationSafetyTests(unittest.TestCase):
    def setUp(self):
        test_root = Path(__file__).resolve().parent / 'test-artifacts'
        test_root.mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=test_root)
        self.root = Path(self.temp.name)
        self.mod = self.root / 'yongle_dadian'
        self.game = self.root / 'game'
        self.fixture()

    def tearDown(self):
        self.temp.cleanup()

    def write(self, path, body):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding='utf-8-sig')

    def fixture(self):
        self.write(self.mod / 'common/modifiers/yongle_world_notification_modifiers.txt', 'yongle_display_sample = { levy_size = 0.01 }')
        self.write(self.mod / 'common/modifiers/yongle_core.txt', 'yongle_persisted = { prowess = 1 }')
        self.write(self.mod / 'events/yongle_sample.txt', 'yongle_sample.1 = { title = yongle_sample_title desc = yongle_sample_desc }')
        body = """ yongle_sample_title:0 "Title"
 yongle_sample_desc:0 "$yongle_sample_title$ [GetModifier('yongle_display_sample').GetDescWithBulletPointEffects]"
 yongle_display_sample:0 "Display"
 yongle_persisted:0 "Persisted"
"""
        for lang in ('english', 'simp_chinese'):
            self.write(self.mod / f'localization/{lang}/yongle_l_{lang}.yml', 'l_' + lang + ':\n' + body)

    def reserve(self, *keys):
        (self.root / 'localization_hash_reservations.json').write_text(json.dumps({'hashes': [localization_hash(k) for k in keys]}), encoding='utf8')

    def apply(self):
        return apply_localization_safety(self.root, self.mod, self.game)

    def test_engine_hash_vectors(self):
        for left, right, expected in [('yongle_world_notification_rebels_4_5', 'dominant_genes_event.0700.b', -22181056), ('yongle_world_feed_wanghou_0_line_100', 'aureliani.0114.c', 1912518206)]:
            self.assertEqual(localization_hash(left), expected & 0xffffffff)
            self.assertEqual(localization_hash(right), expected & 0xffffffff)
        self.assertEqual(localization_hash(''), 0)
        self.assertEqual(localization_hash('foo'), 0xf6a5c420)

    def test_explicit_refs_dollars_and_display_id_follow_mapping(self):
        self.reserve('yongle_sample_title', 'yongle_display_sample')
        report = self.apply()
        mapping = report['key_map']
        self.assertEqual(set(mapping), {'yongle_sample_title', 'yongle_display_sample'})
        script = (self.mod / 'events/yongle_sample.txt').read_text(encoding='utf-8-sig')
        self.assertIn('title = ' + mapping['yongle_sample_title'], script)
        for lang in ('english', 'simp_chinese'):
            loc = parse_language(self.mod / f'localization/{lang}/yongle_l_{lang}.yml')
            self.assertIn('$' + mapping['yongle_sample_title'] + '$', loc['yongle_sample_desc'])
            self.assertIn("GetModifier('" + mapping['yongle_display_sample'] + "')", loc['yongle_sample_desc'])
            self.assertEqual(loc['yongle_persisted'], 'Persisted')

    def test_persistent_id_collision_fails_before_rewrite(self):
        self.reserve('yongle_persisted')
        with self.assertRaisesRegex(AssertionError, 'Implicit localization collision'):
            self.apply()
        self.assertIn('yongle_persisted =', (self.mod / 'common/modifiers/yongle_core.txt').read_text())

    def test_display_used_as_actual_modifier_is_rejected(self):
        self.write(self.mod / 'common/scripted_effects/yongle_bad.txt', 'yongle_bad = { add_character_modifier = { modifier = yongle_display_sample } }')
        with self.assertRaisesRegex(AssertionError, 'Display template used as gameplay state'):
            self.apply()

    def test_registry_is_stable_and_does_not_silently_move(self):
        self.reserve('yongle_sample_title')
        first = self.apply()['key_map']
        self.fixture()
        self.assertEqual(self.apply()['key_map'], first)
        self.fixture()
        self.reserve('yongle_sample_title', first['yongle_sample_title'])
        with self.assertRaisesRegex(AssertionError, 'Published mapping now conflicts'):
            self.apply()

    def test_missing_reference_rejected(self):
        self.write(self.mod / 'events/yongle_bad.txt', 'yongle_bad.1 = { title = yongle_missing }')
        with self.assertRaisesRegex(AssertionError, 'Missing explicit localization'):
            self.apply()

    def test_nested_variable_name_is_never_renamed(self):
        self.write(self.mod / 'common/scripted_effects/yongle_nested.txt', 'yongle_nested = { set_variable = { name = yongle_sample_title value = { value = 1 add = 2 } } }')
        self.reserve('yongle_sample_title')
        with self.assertRaisesRegex(AssertionError, 'Implicit localization collision'):
            self.apply()

    def test_unreferenced_or_dynamic_key_is_not_silently_renamed(self):
        for lang in ('english', 'simp_chinese'):
            file = self.mod / f'localization/{lang}/yongle_l_{lang}.yml'
            file.write_text(file.read_text(encoding='utf-8-sig') + ' yongle_dynamic_only:0 "Dynamic"\n', encoding='utf-8-sig')
        self.reserve('yongle_dynamic_only')
        with self.assertRaisesRegex(AssertionError, 'no explicit reference'):
            self.apply()

    def test_physical_user_override_is_normalized(self):
        registry = self.root / 'localization_key_map.json'
        registry.write_text(json.dumps({'yongle_sample_title': 'yongle_sample_title_loc1'}))
        overrides = self.root / 'localization_overrides.json'
        overrides.write_text(json.dumps({'yongle_sample_title_loc1': '$yongle_sample_title_loc1$ edited'}))
        self.assertEqual(load_user_overrides(overrides, registry), {'yongle_sample_title': '$yongle_sample_title$ edited'})

    def test_ambiguous_user_override_aliases_fail(self):
        registry = self.root / 'localization_key_map.json'
        registry.write_text(json.dumps({'yongle_sample_title': 'yongle_sample_title_loc1'}))
        overrides = self.root / 'localization_overrides.json'
        overrides.write_text(json.dumps({'yongle_sample_title': 'Old', 'yongle_sample_title_loc1': 'New'}))
        with self.assertRaisesRegex(AssertionError, 'Duplicate logical/physical'):
            load_user_overrides(overrides, registry)

    def test_non_bijective_registry_rejected(self):
        (self.root / 'localization_key_map.json').write_text(json.dumps({'yongle_sample_title': 'yongle_same', 'yongle_sample_desc': 'yongle_same'}))
        with self.assertRaisesRegex(AssertionError, 'Non-bijective'):
            self.apply()


if __name__ == '__main__':
    unittest.main()
