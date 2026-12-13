import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ghost_to_hugo import convert_ghost_date, convert_post, create_hugo_frontmatter, get_post_tags


class ConversionTests(unittest.TestCase):
    def test_visibility_and_status(self):
        for visibility in ('members', 'paid', 'tiers', None):
            post = {'status': 'published', 'visibility': visibility}
            self.assertIn('draft: true', create_hugo_frontmatter(post))
        self.assertIn('draft: true', create_hugo_frontmatter({}))
        self.assertIn('draft: false', create_hugo_frontmatter({'status': 'published'}))

    def test_metadata(self):
        title = 'A "quoted" title\ncontinued'
        self.assertIn('title: ' + json.dumps(title), create_hugo_frontmatter({'title': title}))
        tags = [{'id': 1, 'name': '#notes'}, {'id': 2, 'name': 'staff', 'visibility': 'internal'},
                {'id': 3, 'name': 'science'}]
        links = [{'post_id': 7, 'tag_id': tag['id']} for tag in tags]
        self.assertEqual(get_post_tags(7, tags, links), ['science'])

    def test_dates(self):
        self.assertEqual(convert_ghost_date(0), convert_ghost_date('1970-01-01 00:00:00'))
        self.assertEqual(convert_ghost_date(0), convert_ghost_date('1970-01-01T00:00:00Z'))

    def test_output_files(self):
        with tempfile.TemporaryDirectory() as directory:
            post = {'slug': 'first', 'markdown': 'Original body'}
            path = Path(directory, convert_post(post, directory))
            with self.assertRaises(FileExistsError):
                convert_post(dict(post, markdown='Replacement'), directory)
            self.assertTrue(path.read_text().endswith('Original body'))
            with self.assertRaises(ValueError):
                convert_post(dict(post, slug='nested/name'), directory)
            with self.assertRaises(ValueError):
                convert_post({'slug': 'empty'}, directory)

    def test_partial_import_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            export = Path(directory, 'backup.json')
            export.write_text(json.dumps({'db': [{'data': {'posts': [{'slug': 'empty'}]}}]}))
            result = subprocess.run([sys.executable, str(Path(__file__).with_name('ghost_to_hugo.py')),
                                     str(export), directory], capture_output=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn(b'Converted 0/1', result.stdout)
