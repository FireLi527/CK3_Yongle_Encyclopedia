"""Meaningful regressions for patch diagnostics and source-preserving parsing."""
import unittest
from script_blocks import blocks, block, body, top_scalar, scalar_fields, first_block, declaration_prefix, ScriptBlockError
from script_patch import PatchContext, PatchError, replace_once

class BlockTests(unittest.TestCase):
    def test_explicit_first_nested_lookup(self):
        text='outer={inner={value=1} inner={value=2}}'
        self.assertEqual(first_block(text,'inner')[2],'value=1')
    def test_immediate_lookup_does_not_silently_recurse(self):
        with self.assertRaises(ScriptBlockError):body('outer={inner={}}','inner')
    def test_optional_assignment_without_whitespace(self):
        self.assertEqual(body('a?={x=yes}','a'),'x=yes')
    def test_typed_declaration_is_explicit(self):
        text='scripted_effect event.1.helper={x=yes}\nevent.1={hidden=yes}'
        entries=list(blocks(text))
        self.assertEqual(declaration_prefix(text,entries[0][1]),'scripted_effect')
        self.assertIsNone(declaration_prefix(text,entries[1][1]))
    def test_inline_siblings(self):
        text='a = { x = { yes = no } } b ?= { y = yes }'
        self.assertEqual([x[0] for x in blocks(text)],['a','b'])
        self.assertEqual(body(text,'a'),' x = { yes = no } ')
        self.assertEqual(body(text,'b'),' y = yes ')
    def test_offsets_roundtrip(self):
        text='prefix = yes\n  sample ?= { value = 3 }\n'
        name,start,opening,end=next(blocks(text))
        self.assertEqual(text[start:end],'  sample ?= { value = 3 }')
        self.assertEqual(text[opening:end],'{ value = 3 }')
    def test_comments_and_escaped_quotes(self):
        text=r'a = { name = "a \" } # {" x = { yes = no } }'+' # }\n'+'b = { }'
        self.assertEqual([x[0] for x in blocks(text)],['a','b'])
        self.assertEqual([x[0] for x in blocks(body(text,'a'))],['x'])
    def test_comment_between_operator_and_open(self):
        self.assertEqual(body('a ?= # comment }\n { x = yes }','a'),' x = yes ')
    def test_comment_attached_to_value(self):
        self.assertEqual([x[0] for x in blocks('x = yes# {\na = {}')],['a'])
    def test_braces_in_string(self):
        self.assertEqual(body('a={name="} {"}','a'),'name="} {"')
    def test_backslash_before_closing_quote(self):
        self.assertEqual([x[0] for x in blocks('a = { name="path\\\\" } b={}')],['a','b'])
    def test_unicode(self):
        self.assertEqual(body('a = { text="名字 }" }','a'),' text="名字 }" ')
    def test_no_fake_header_in_string(self):
        self.assertEqual(list(blocks('text="fake={}"')),[])
    def test_incomplete_native_block_is_not_yielded(self):
        self.assertEqual([x[0] for x in blocks('a={} broken={')],['a'])
    def test_unterminated_string_hides_braces(self):
        self.assertEqual(list(blocks('name="unclosed a={}')),[])
    def test_duplicate_fails_with_context(self):
        with self.assertRaisesRegex(ScriptBlockError,r'events/a.txt \[render\].*expected 1, found 2'):
            body('a={} a={}','a',source='events/a.txt',stage='render')
    def test_missing_fails_with_context(self):
        with self.assertRaisesRegex(ScriptBlockError,'found 0'):
            block('x={}','missing',source='test.txt')
    def test_leading_blank_compatibility(self):
        text='before=yes\n\n  a = {}'
        self.assertEqual(text[block(text,'a')[0]:],'\n  a = {}')
        self.assertEqual(text[block(text,'a',leading_blanks=False)[0]:],'  a = {}')
    def test_scalar_excludes_children(self):
        self.assertEqual(top_scalar('immediate={scope=character type=letter_event} hidden=yes scope=artifact','scope'),'artifact')
        self.assertIsNone(top_scalar('immediate={scope=character}','scope'))
    def test_scalar_value_spans(self):
        text='visible = "[And(x, y)]" child={visible=no} visible = yes'
        values=[(start,end,value) for name,start,end,value in scalar_fields(text) if name=='visible']
        self.assertEqual([x[2] for x in values],['"[And(x, y)]"','yes'])
        self.assertTrue(all(text[a:z]==v for a,z,v in values))
    def test_comparison_is_not_a_named_block(self):
        self.assertEqual(list(blocks('value >= { add = 1 }')),[])

class PatchTests(unittest.TestCase):
    def setUp(self):self.patch=PatchContext('events/a.txt','preview')
    def test_exact_matches(self):
        self.assertEqual(self.patch.replace('x x','x','y',expected=2),'y y')
    def test_explicit_partial_replacement(self):
        self.assertEqual(self.patch.replace('x x','x','y',expected=2,count=1),'y x')
    def test_missing_is_diagnostic(self):
        with self.assertRaisesRegex(PatchError,r'events/a.txt \[preview\].*expected 1 match.*found 0'):
            self.patch.once('absent','x','y')
    def test_extra_match_fails_before_partial_replace(self):
        with self.assertRaisesRegex(PatchError,'found 2'):
            self.patch.replace('x x','x','y',expected=1,count=1)
    def test_invalid_contracts(self):
        for old,expected,count in [('',1,None),('x',0,None),('x',True,None),('x',1,0),('x',1,2)]:
            with self.subTest(old=old,expected=expected,count=count):
                with self.assertRaises(ValueError):self.patch.replace('x',old,'y',expected=expected,count=count)
    def test_required_context(self):
        with self.assertRaises(ValueError):PatchContext('','').once('x','x','y')
    def test_original_text_unchanged_on_error(self):
        text='x x'
        with self.assertRaises(PatchError):self.patch.once(text,'x','y')
        self.assertEqual(text,'x x')
    def test_regex_callback_and_compiled_pattern(self):
        import re
        self.assertEqual(self.patch.replace_regex('x1 x2',re.compile(r'x(\d)'),lambda m:'y'+m[1],expected=2),'y1 y2')
    def test_regex_expected_absence_is_checked(self):
        self.assertEqual(self.patch.replace_regex('none',r'x','y',expected=0),'none')
        with self.assertRaises(PatchError):self.patch.replace_regex('x',r'x','y',expected=0)
    def test_regex_drift_fails_before_callback(self):
        calls=[]
        with self.assertRaises(PatchError):
            self.patch.replace_regex('x x',r'x',lambda m:calls.append(m[0]) or 'y',expected=1)
        self.assertEqual(calls,[])
    def test_regex_flags_and_partial_replacement(self):
        import re
        self.assertEqual(self.patch.replace_regex('X x','x','y',expected=2,flags=re.I,count=1),'y x')
    def test_regex_invalid_contract(self):
        for pattern,expected in [('',0),('x',-1),('x',True)]:
            with self.assertRaises(ValueError):self.patch.replace_regex('x',pattern,'y',expected=expected)
    def test_gate_fields_preserve_native_and_add_missing(self):
        self.assertEqual(self.patch.gate_fields('shown = { old=yes }',{'shown':'guard=yes','valid':'guard=yes'}),
                         '\n    valid = { guard=yes }\nshown = {\n        guard=yes\n old=yes }')
    def test_duplicate_gate_field_fails(self):
        with self.assertRaisesRegex(PatchError,'expected zero or one block, found 2'):
            self.patch.gate_fields('shown={} shown={}',{'shown':'guard=yes'})
    def test_same_anchor_outside_target_block_is_not_modified(self):
        text='window={anchor=yes} other={anchor=yes}'
        self.assertEqual(self.patch.replace_in_block(text,'window','anchor=yes','anchor=no',expected=1),
                         'window={anchor=no} other={anchor=yes}')
    def test_named_block_replacement(self):
        self.assertEqual(self.patch.replace_block('a={} b={x=yes}','b','b={x=no}'),'a={} b={x=no}')
    def test_body_replacement_preserves_header(self):
        self.assertEqual(self.patch.replace_block('a ?= { x=yes }','a',' y=no ',body_only=True),'a ?= { y=no }')
    def test_remove_does_not_match_quoted_block(self):
        self.assertEqual(self.patch.replace_block('text="a={}" a={}','a',''),'text="a={}" ')
    def test_replace_once_requires_explicit_context(self):
        self.assertEqual(replace_once('x','x','y',source='a.txt',stage='test'),'y')

if __name__=='__main__':unittest.main()
