'use strict'
/* global require */

const path = require('path')
const {spawn} = require('child_process')
const argTestPath = process.argv[2]
const verbose = process.argv[3] === '-v'
const restrict = process.argv[4]
const source_map = process.argv[5] === '1'
const builder = process.argv[6]
const strict = process.argv[7] === '1'
const testTransformer = require('./transformer')
const TEST_ID = Date.now() + ''
const CodeAltimeter = require('@flexio-oss/code-altimeter-js')
// Must match NO_TESTS_EXIT_CODE in src/cmd/Tasks/Test.py
const NO_TESTS_EXIT_CODE = 78

CodeAltimeter.testsPath(argTestPath, (testsPath) => {
  if (restrict) {
    console.log('\x1b[46m%s\x1b[0m', ' Restrict :' + restrict)
    testsPath = testsPath.filter((name) => {
      const re = new RegExp('.*\/' + restrict + '.*')
      return re.test(name)
    })
  }

  if (testsPath.length === 0) {
    // Not an error by itself: Test.py fails the run only if no module ran any test
    console.log(' No test found in ' + argTestPath + (restrict ? ' matching restrict: ' + restrict : ''))
    process.exit(NO_TESTS_EXIT_CODE)
  }

  if (verbose) {
    console.log('\x1b[46m%s\x1b[0m', ' Find tests entries :')
    console.log(testsPath)
  }

  testsPath.unshift(CodeAltimeter.entries.before)
  testsPath.push(CodeAltimeter.entries.after)

  testTransformer(
    TEST_ID,
    testsPath,
    {
      'process.env.TEST_VERBOSE': JSON.stringify((verbose) ? 1 : 0)
    },
    (filePath, sourceMap, strictMode) => {
      const args = ['--stack-trace-limit=100000']
      if (strictMode) {
        args.push('--unhandled-rejections=strict')
      }
      if (sourceMap) {
        args.push('--enable-source-maps')
      }
      args.push(filePath)
      const p = spawn('node',
        args,
        {
          cwd: path.resolve(),
          env: process.env,
          stdio: [process.stdin, process.stdout, process.stderr]
        }
      )

      p.on('close', (code, signal) => {
        if (code === null) {
          // Killed by a signal (OOM killer, segfault, CI timeout...): exit(null) would mean success
          console.error(`Test child process killed by signal ${signal}`)
          process.exit(1)
        }
        console.log(`Test child process exited with code ${code}`)
        process.exit(code)
      })
    },
    source_map,
    strict,
    builder
  )
})
