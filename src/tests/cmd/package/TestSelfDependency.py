import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from cmd.Options import Options
from cmd.Tasks.Install.Install import Install
from cmd.package.HBShedPackageHandler import HBShedPackageHandler


class TestSelfDependency(unittest.TestCase):

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.options = Options()
        self.options.quiet = True

    def package(self, path, name, config, **dependencies):
        path.mkdir(parents=True, exist_ok=True)
        (path / 'package.json').write_text(json.dumps({
            'name': name, 'version': '1.0.0', 'hotballoon-shed': config, **dependencies
        }))

    def install(self):
        install = Install(self.options, HBShedPackageHandler(self.root), self.root)
        with patch.object(install, 'exec'):
            install.process()

    def test_root_cannot_depend_on_itself(self):
        self.package(self.root / 'node_modules' / '@scope' / 'root', '@scope/root', {})
        for key in ['dependencies', 'devDependencies']:
            with self.subTest(key=key):
                self.package(self.root, '@scope/root', {}, **{key: {'@scope/root': '1.0.0'}})
                with self.assertRaisesRegex(ValueError, '@scope/root.*itself'):
                    self.install()

    def test_module_cannot_list_itself_as_a_sibling(self):
        self.package(self.root, 'root', {'modules': ['child']})
        for key in ['dependencies', 'devDependencies']:
            with self.subTest(key=key):
                self.package(self.root / 'child', 'child', {
                    'module': {'parent': {'name': 'root'}, key: ['child']}
                })
                with self.assertRaisesRegex(ValueError, 'child.*itself'):
                    self.install()

    def test_module_can_depend_on_a_sibling(self):
        self.package(self.root, 'root', {'modules': ['first', 'second']})
        self.package(self.root / 'first', 'first', {
            'module': {'parent': {'name': 'root'}, 'dependencies': ['second']}
        })
        self.package(self.root / 'second', 'second', {'module': {'parent': {'name': 'root'}}})
        self.install()

    def test_bypass_dependency_check(self):
        self.options.bypass_dep_check = True
        self.package(self.root, 'root', {}, dependencies={'root': '1.0.0'})
        self.install()
