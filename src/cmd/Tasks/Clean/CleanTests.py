import shutil
from pathlib import Path

from cmd.Tasks.Task import Task
from cmd.Tasks.Tasks import Tasks
from cmd.package.modules.Module import Module
from cmd.package.modules.ModulesHandler import ModulesHandler


class CleanTests(Task):
    NAME = Tasks.CLEAN_TESTS

    def __modules_clean(self):
        if self.package.config().has_modules():
            modules: ModulesHandler = ModulesHandler(self.package)
            module: Module
            for module in modules.modules:
                CleanTests(self.options, module.package, module.package.cwd).process()

    def __remove(self, kind: str, path: Path):
        if self.options.debug:
            print('try to clean ' + kind + ' at : ' + path.as_posix())
        root: Path = self.package.cwd.resolve()
        resolved: Path = path.resolve()
        if resolved == root or root not in resolved.parents:
            raise ValueError('Refusing to clean ' + kind + ' outside of the package dir : ' + resolved.as_posix())
        if path.is_dir():
            shutil.rmtree(path.as_posix())
            print('CLEAN ' + kind + ' : ' + self.package.name())

    def process(self):
        config = self.package.config()
        cwd: Path = self.package.cwd

        # Paths are built here rather than with test_dir()/browser_test_dir(), which raise when the dir is missing
        if config.has_test() and config.has_test_dir():
            self.__remove('TESTS', cwd / config.test()[config.TEST_PATH_KEY])
        elif self.options.debug:
            print('No Test in config for : ' + self.package.name())

        # Holds E2E specs, fixtures and visual references (`*-snapshots` dirs next to specs)
        if config.has_browser_test() and config.browser_has_test_dir():
            self.__remove('BROWSER TESTS', cwd / config.browser_test()[config.BROWSER_TEST_PATH_KEY])
        elif self.options.debug:
            print('No browser test in config for : ' + self.package.name())

        if self.options.module_only is not True:
            self.__modules_clean()
