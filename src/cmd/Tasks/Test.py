from __future__ import annotations

import os
import sys
from pathlib import Path
from subprocess import Popen
import shutil
from typing import List, Optional

from cmd.Options import Options
from cmd.Tasks.Task import Task
from cmd.Tasks.Tasks import Tasks
from cmd.package.HBShedPackageHandler import HBShedPackageHandler
from cmd.package.modules.Module import Module
from cmd.package.modules.ModulesHandler import ModulesHandler

# Must match NO_TESTS_EXIT_CODE in src/build/code-altimeter-js/test.js
NO_TESTS_EXIT_CODE = 78


class TestRunSummary:
    """Shared across the recursive Test tasks of a single run."""

    def __init__(self) -> None:
        self.tested: List[str] = []
        self.without_tests: List[str] = []


class Test(Task):
    NAME = Tasks.TEST

    def __init__(self, options: Options, package: Optional[HBShedPackageHandler], cwd: Path,
                 summary: Optional[TestRunSummary] = None) -> None:
        super().__init__(options, package, cwd)
        self.__is_root: bool = summary is None
        self.__summary: TestRunSummary = summary if summary is not None else TestRunSummary()

    def __modules_test(self):
        if self.package.config().has_modules():
            print('TEST for modules')
            modules: ModulesHandler = ModulesHandler(self.package)
            module: Module
            for module in modules.modules:
                Test(self.options, module.package, module.package.cwd, self.__summary).process()

    def __ensure_clean(self):
        if self.options.clean is not None:
            cache: Path = Path('/tmp/hotballoon-shed/cache')
            if cache.is_dir():
                shutil.rmtree(cache.as_posix())
                print('**** CLEAN TEST CACHE')

    def __ensure_builder(self):
        if not self.package.config().has_builder():
            raise KeyError('No builder found into `hotballoon-shed` configuration')

    def __test(self):
        self.__ensure_builder()
        self.__ensure_clean()
        print('TEST : ' + self.package.name(), flush=True)

        if not self.package.config().has_tester():
            raise KeyError('No tester found into `hotballoon-shed` configuration')

        tester: Path = Path(os.path.dirname(
            os.path.realpath(__file__)) + '/../../build/' + self.package.config().tester() + '/test.js')
        tester.resolve()

        if not tester.is_file():
            raise FileNotFoundError('No tester file found for this tester : ' + self.package.config().tester())

        verbose: str = '-v' if self.options.debug else ''
        restrict: str = self.options.restrict if self.options.restrict is not None else ''
        source_map: str = '1' if self.options.source_map else '0'
        strict: str = '1' if self.options.strict else '0'
        child: Popen = self.exec(
            ['node', tester.as_posix(), self.package.config().test_dir().as_posix(), verbose, restrict, source_map,
             self.package.config().builder(), strict])

        code: int = child.returncode
        if code == NO_TESTS_EXIT_CODE:
            # Reported at the end of the run: must not prevent testing the other modules
            self.__summary.without_tests.append(self.package.name())
        elif code != 0:
            # A negative code means the tester was killed by a signal
            sys.exit(code if code > 0 else 1)
        else:
            self.__summary.tested.append(self.package.name())

    def __conclude(self):
        missing: List[str] = self.__summary.without_tests
        if len(missing) == 0:
            return

        what: str = 'test' if self.options.restrict is None else 'test matching `' + self.options.restrict + '`'

        # The run succeeds as long as at least one module (this one or a sub-module) ran tests
        if len(self.__summary.tested) > 0:
            print('**** No ' + what + ' in: ' + ', '.join(missing))
            return

        sys.stderr.write('\033[31mNo ' + what + ' found in: ' + ', '.join(missing) + '\x1b[0m\n')
        sys.exit(1)

    def process(self):
        if self.package.config().has_test():
            self.__test()
        else:
            print('NO TEST : ' + self.package.name())

        if self.options.module_only is not True:
            self.__modules_test()

        if self.__is_root:
            self.__conclude()
