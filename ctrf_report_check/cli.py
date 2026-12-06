"""Check the shape of a saved CTRF report."""
import json
import re
import sys
from typing import Optional

ROOT = set('baseline extra generatedBy insights provenance reportFormat reportId results runId specVersion timestamp'.split())
RESULTS = set('environment errors extra summary tests tool'.split())
TOOL = set('extra name version'.split())
SUMMARY = set('duration extra failed flaky other passed pending skipped start stop suites tests'.split())
SHALLOW = [
    ('id', 'nonempty'), ('testId', 'nonempty'), ('executionId', 'nonempty'),
    ('attemptId', 'nonempty'), ('description', 'str'), ('start', 'int'),
    ('stop', 'int'), ('suite', 'list'), ('message', 'str'), ('trace', 'str'),
    ('assertionFailures', 'list'), ('snippet', 'str'), ('ai', 'str'),
    ('line', 'int'), ('rawStatus', 'str'), ('tags', 'list'), ('labels', 'dict'),
    ('type', 'str'), ('filePath', 'str'), ('retries', 'count'),
    ('retryAttempts', 'list'), ('stdout', 'list'), ('stderr', 'list'),
    ('threadId', 'str'), ('browser', 'str'), ('device', 'str'),
    ('screenshot', 'str'), ('attachments', 'list'), ('parameters', 'dict'),
    ('steps', 'list'), ('insights', 'dict'),
]
TEST = set('name status duration flaky extra'.split()) | {key for key, _ in SHALLOW}


def valid(value, kind):
    if kind == 'nonempty':
        return type(value) is str and len(value) > 0
    if kind == 'count':
        return type(value) is int and value >= 0
    return type(value) is {'str': str, 'int': int, 'list': list, 'dict': dict, 'bool': bool}[kind]


def kebab(key):
    return re.sub(r'(?<!^)(?=[A-Z])', '-', key).lower()


def unknown(obj, allowed, prefix):
    for key in obj:
        if key not in allowed:
            display = key if re.fullmatch(r'[A-Za-z0-9_-]+', key) else json.dumps(key, ensure_ascii=True)
            return prefix + display
    return None


def optional(obj, fields, prefix):
    for key, kind in fields:
        if key in obj and not valid(obj[key], kind):
            return prefix + kebab(key)
    return None


def reject_constant(value):
    raise ValueError('non-standard constant')


def parse_integer(value):
    negative = value.startswith('-')
    digits = value[1:] if negative else value
    number = 0
    for offset in range(0, len(digits), 9):
        chunk = digits[offset:offset + 9]
        number = number * (10 ** len(chunk)) + int(chunk)
    return -number if negative else number


def decide(data: bytes) -> Optional[str]:
    try:
        obj = json.loads(data.decode('utf-8'), parse_constant=reject_constant, parse_int=parse_integer)
    except (UnicodeDecodeError, ValueError, RecursionError):
        return 'not-json'
    if type(obj) is not dict:
        return 'not-object'
    error = unknown(obj, ROOT, 'unknown-root:')
    if error:
        return error
    if 'reportFormat' not in obj:
        return 'missing-report-format'
    if obj['reportFormat'] != 'CTRF':
        return 'bad-report-format'
    if 'specVersion' not in obj:
        return 'missing-spec-version'
    if type(obj['specVersion']) is not str or not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', obj['specVersion']):
        return 'bad-spec-version'
    error = optional(obj, [('reportId', 'nonempty'), ('runId', 'nonempty'), ('timestamp', 'str'),
                           ('generatedBy', 'str'), ('provenance', 'dict'), ('insights', 'dict'),
                           ('baseline', 'dict'), ('extra', 'dict')], 'bad-')
    if error:
        return error
    if 'results' not in obj:
        return 'missing-results'
    results = obj['results']
    if type(results) is not dict:
        return 'bad-results'
    error = unknown(results, RESULTS, 'unknown-results:')
    if error:
        return error
    if 'tool' not in results:
        return 'missing-tool'
    tool = results['tool']
    if type(tool) is not dict:
        return 'bad-tool'
    error = unknown(tool, TOOL, 'unknown-tool:')
    if error:
        return error
    if 'name' not in tool:
        return 'missing-tool-name'
    if not valid(tool['name'], 'nonempty'):
        return 'bad-tool-name'
    error = optional(tool, [('version', 'str'), ('extra', 'dict')], 'bad-tool-')
    if error:
        return error
    if 'summary' not in results:
        return 'missing-summary'
    summary = results['summary']
    if type(summary) is not dict:
        return 'bad-summary'
    error = unknown(summary, SUMMARY, 'unknown-summary:')
    if error:
        return error
    for key, kind in [(key, 'count') for key in ('tests', 'passed', 'failed', 'skipped', 'pending', 'other')] + [('start', 'int'), ('stop', 'int')]:
        if key not in summary:
            return 'missing-summary-' + key
        if not valid(summary[key], kind):
            return 'bad-summary-' + key
    if summary['stop'] < summary['start']:
        return 'stop-before-start'
    error = optional(summary, [('flaky', 'count'), ('suites', 'count'), ('duration', 'int'), ('extra', 'dict')], 'bad-summary-')
    if error:
        return error
    if 'tests' not in results:
        return 'missing-tests'
    tests = results['tests']
    if type(tests) is not list:
        return 'bad-tests'
    error = optional(results, [('environment', 'dict'), ('errors', 'list'), ('extra', 'dict')], 'bad-results-')
    if error:
        return 'bad-environment' if error == 'bad-results-environment' else 'bad-errors' if error == 'bad-results-errors' else error
    if summary['tests'] != len(tests):
        return 'count-mismatch'
    for index, test in enumerate(tests):
        suffix = ':' + str(index)
        if type(test) is not dict:
            return 'bad-test' + suffix
        error = unknown(test, TEST, 'unknown-test' + suffix + ':')
        if error:
            return error
        for key, kind in [('name', 'nonempty'), ('status', 'str'), ('duration', 'int')]:
            if key not in test:
                return 'missing-test-' + key + suffix
            if not valid(test[key], kind) or (key == 'status' and test[key] not in ('passed', 'failed', 'skipped', 'pending', 'other')):
                return 'bad-test-' + key + suffix
        error = optional(test, [('flaky', 'bool'), ('extra', 'dict')] + SHALLOW, 'bad-test-')
        if error:
            return error + suffix
    return None


def run(argv, read, out, err) -> int:
    if len(argv) != 2:
        err.write('usage: ctrf-report-check FILE\n')
        return 2
    try:
        data = read(argv[1])
    except OSError:
        out.write('fail: unreadable\n')
        return 2
    code = decide(data)
    out.write('fail: ' + code + '\n' if code is not None else 'ok\n')
    return 1 if code is not None else 0


def main():
    def read(path):
        with open(path, 'rb') as report:
            return report.read()
    raise SystemExit(run(sys.argv, read, sys.stdout, sys.stderr))
