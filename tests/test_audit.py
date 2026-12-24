import json
from pathlib import Path
import tempfile
import unittest
from audit import inspect_html,run
from common import observations,valid_url

ROOT=Path(__file__).parent.parent
class MetadataTests(unittest.TestCase):
    def test_complete_declarations(self):
        result=inspect_html((ROOT/'fixtures/limits.html').read_text())
        self.assertEqual(result['issues'],[])
    def test_title_entities(self):
        self.assertEqual(inspect_html('<title>A &amp; B</title>')['titles'],['A & B'])
    def test_duplicate_description_attributes(self):
        self.assertIn('multiple_description',inspect_html('<meta name="description" content="A"><meta name="Description" content="B">')['issues'])
    def test_valueless_metadata_names_do_not_crash(self):
        result=inspect_html('<meta name><link rel><h1>Actual heading</h1>')
        self.assertIn('missing_description',result['issues'])
        self.assertIn('missing_canonical',result['issues'])
        self.assertEqual(result['h1'],['Actual heading'])
    def test_script_heading_not_counted(self):
        result=inspect_html('<script>const x="<h1>Fake</h1>";</script><h1>Real</h1>')
        self.assertEqual(result['h1'],['Real'])
    def test_heading_nested_text(self):
        self.assertEqual(inspect_html('<h1>A <em>clear</em> heading</h1>')['h1'],['A clear heading'])
    def test_canonical_conflict(self):
        result=inspect_html('<link rel="alternate canonical" href="https://a.test/"><link rel="canonical" href="https://b.test/">')
        self.assertIn('conflicting_canonicals',result['issues'])
    def test_relative_canonical_review(self):
        self.assertIn('relative_canonical_requires_review',inspect_html('<link rel="canonical" href="../next">')['issues'])
    def test_bad_canonical_scheme(self):
        self.assertIn('unsupported_canonical',inspect_html('<link rel="canonical" href="javascript:void(0)">')['issues'])
    def test_existing_output_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory)/'out';out.mkdir();(out/'keep').write_text('original')
            with self.assertRaises(FileExistsError):run(ROOT/'fixtures/manifest.json',out)
            self.assertEqual((out/'keep').read_text(),'original')
    def test_demo_summary_and_duplicates(self):
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory)/'out';counts=run(ROOT/'fixtures/manifest.json',out)
            self.assertEqual(counts,{'needs_review':3,'ok':1,'not_checked':1})
            data=json.loads((out/'report.json').read_text())
            self.assertEqual(len(data['duplicate_groups']),2)
    def test_path_escape(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/'m.json';p.write_text(json.dumps({'mode':'manual','pages':[{'url':'https://example.test/','status':'completed','success':True,'http_status':200,'truncated':False,'path':'../escape'}]}))
            with self.assertRaises(ValueError):observations(p)
    def test_embedded_credentials_refused(self):
        with self.assertRaises(ValueError):valid_url('https://user:pass@example.test/')
