import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from cmd.package.HBShedPackageHandler import HBShedPackageHandler
from cmd.package.modules.ModulesHandler import ModulesHandler


class TestModulesHandler(unittest.TestCase):

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        for name in ['first', 'second']:
            path = self.root / name
            path.mkdir()
            (path / 'package.json').write_text(json.dumps({
                'name': name,
                'hotballoon-shed': {'module': {'parent': {'name': 'root'}}}
            }))

    def load_modules(self, modules):
        (self.root / 'package.json').write_text(json.dumps({
            'name': 'root',
            'hotballoon-shed': {'modules': modules}
        }))
        return ModulesHandler(HBShedPackageHandler(self.root)).modules

    def test_duplicate_module(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate module for root : first'):
            self.load_modules(['first', 'second', 'first'])

    def test_same_directory_through_another_path(self):
        with self.assertRaisesRegex(ValueError, r'second/\.\./first'):
            self.load_modules(['first', 'second/../first'])

    def test_keep_module_order(self):
        modules = self.load_modules(['second', 'first'])
        self.assertEqual([module.name for module in modules], ['second', 'first'])
