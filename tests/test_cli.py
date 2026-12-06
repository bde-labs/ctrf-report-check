import copy
import io
import json
import unittest

from ctrf_report_check.cli import decide, run

BASE = {"reportFormat": "CTRF", "specVersion": "1.0.0", "results": {
    "tool": {"name": "tool"},
    "summary": {"tests": 1, "passed": 1, "failed": 0, "skipped": 0,
                "pending": 0, "other": 0, "start": 0, "stop": 1},
    "tests": [{"name": "test", "status": "passed", "duration": 1}]}}
PINNED = json.loads('{\n  "reportFormat": "CTRF",\n  "specVersion": "01.02.03",\n  "reportId": "r1",\n  "runId": "run",\n  "timestamp": "",\n  "generatedBy": "",\n  "provenance": {\n    "inputs": "not-an-array"\n  },\n  "insights": {\n    "rate": true\n  },\n  "baseline": {\n    "changed": "nope"\n  },\n  "extra": {\n    "bag": [\n      1,\n      null,\n      "x"\n    ]\n  },\n  "results": {\n    "tool": {\n      "name": "démo",\n      "version": "",\n      "extra": {\n        "n": [\n          null\n        ]\n      }\n    },\n    "summary": {\n      "tests": 1,\n      "passed": 1,\n      "failed": 0,\n      "skipped": 0,\n      "pending": 0,\n      "other": 0,\n      "start": 100000000000000000000000000000000000000000000000000000000000000000000000000000000,\n      "stop": 100000000000000000000000000000000000000000000000000000000000000000000000000000000,\n      "flaky": 0,\n      "suites": 0,\n      "duration": -1,\n      "extra": {\n        "k": false\n      }\n    },\n    "tests": [\n      {\n        "name": "測",\n        "status": "passed",\n        "duration": -2,\n        "flaky": true,\n        "extra": {\n          "arr": [\n            1,\n            null,\n            "s"\n          ],\n          "n": 1\n        },\n        "id": "not-a-uuid",\n        "testId": "t",\n        "executionId": "e",\n        "attemptId": "a",\n        "description": "",\n        "start": -5,\n        "stop": -4,\n        "suite": [\n          "not-an-object"\n        ],\n        "message": "",\n        "trace": "",\n        "assertionFailures": [\n          "bad"\n        ],\n        "snippet": "",\n        "ai": "",\n        "line": -1,\n        "rawStatus": "",\n        "tags": [\n          1\n        ],\n        "labels": {\n          "ok": [\n            1,\n            null\n          ]\n        },\n        "type": "",\n        "filePath": "",\n        "retries": 0,\n        "retryAttempts": [\n          "bad"\n        ],\n        "stdout": [\n          null\n        ],\n        "stderr": [\n          1\n        ],\n        "threadId": "",\n        "browser": "",\n        "device": "",\n        "screenshot": "",\n        "attachments": [\n          "missing-file"\n        ],\n        "parameters": {\n          "p": null\n        },\n        "steps": [\n          "not-an-object"\n        ],\n        "insights": {\n          "formula": "nope"\n        }\n      }\n    ],\n    "environment": {\n      "os": 1\n    },\n    "errors": [\n      "not-an-object"\n    ],\n    "extra": {\n      "child": [\n        null\n      ]\n    }\n  }\n}')

class CheckerTests(unittest.TestCase):
    def check_data(self, data, expected):
        self.assertEqual(decide(data), expected)
        out, err = io.StringIO(), io.StringIO()
        status = run(["checker", "report"], lambda path: data, out, err)
        self.assertEqual(status, 0 if expected is None else 1)
        self.assertEqual(out.getvalue(), "ok\n" if expected is None else "fail: " + expected + "\n")
        self.assertEqual(err.getvalue(), "")

    def check_report(self, report, expected):
        self.check_data(json.dumps(report, ensure_ascii=True).encode(), expected)

    def test_clean(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        pass
        self.check_report(report, None)

    def test_clean_all_optional_shallow(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report = PINNED
        self.check_report(report, None)

    def test_empty(self):
        self.check_data(b'', 'not-json')

    def test_whitespace(self):
        self.check_data(b'  \n', 'not-json')

    def test_bom(self):
        self.check_data(b'\xef\xbb\xbf{}', 'not-json')

    def test_bad_utf8(self):
        self.check_data(b'\xff', 'not-json')

    def test_truncated(self):
        self.check_data(b'{', 'not-json')

    def test_trailing(self):
        self.check_data(b'{} {}', 'not-json')

    def test_leading_zero_json_number(self):
        self.check_data(b'01', 'not-json')

    def test_top_array(self):
        self.check_data(b'[]', 'not-object')

    def test_top_null(self):
        self.check_data(b'null', 'not-object')

    def test_top_string(self):
        self.check_data(b'"x"', 'not-object')

    def test_top_number(self):
        self.check_data(b'1', 'not-object')

    def test_top_bool(self):
        self.check_data(b'true', 'not-object')

    def test_unicode_names(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        tool["name"] = "démo"; test["name"] = "測"
        self.check_report(report, None)

    def test_big_start(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary["start"] = summary["stop"] = 10**80
        self.check_report(report, None)
        data = json.dumps(BASE).encode()
        huge = b'9' * 5000
        self.check_data(data.replace(b'"duration": 1', b'"duration": -' + huge), None)
        self.check_data(data.replace(b'"start": 0', b'"start": ' + huge), 'stop-before-start')
        self.check_data(data.replace(b'"tests": 1', b'"tests": ' + huge), 'count-mismatch')

    def test_unknown_root(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report["nope"] = 1
        self.check_report(report, 'unknown-root:nope')

    def test_missing_report_format(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        del report["reportFormat"]
        self.check_report(report, 'missing-report-format')

    def test_bad_report_format(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report["reportFormat"] = "ctrf"
        self.check_report(report, 'bad-report-format')

    def test_report_format_bool(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report["reportFormat"] = True
        self.check_report(report, 'bad-report-format')

    def test_missing_spec_version(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        del report["specVersion"]
        self.check_report(report, 'missing-spec-version')

    def test_spec_prerelease(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report["specVersion"] = "1.2.3-rc"
        self.check_report(report, 'bad-spec-version')

    def test_spec_build(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report["specVersion"] = "1.2.3+build"
        self.check_report(report, 'bad-spec-version')

    def test_spec_short(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report["specVersion"] = "1.2"
        self.check_report(report, 'bad-spec-version')

    def test_spec_space(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report["specVersion"] = "1.2.3 "
        self.check_report(report, 'bad-spec-version')

    def test_spec_leading_zeros(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report["specVersion"] = "01.02.03"
        self.check_report(report, None)

    def test_spec_number(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report["specVersion"] = 1
        self.check_report(report, 'bad-spec-version')

    def test_bad_report_id_empty(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report["reportId"] = ""
        self.check_report(report, 'bad-report-id')

    def test_bad_report_id_type(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report["reportId"] = True
        self.check_report(report, 'bad-report-id')

    def test_bad_run_id_empty(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report["runId"] = ""
        self.check_report(report, 'bad-run-id')

    def test_bad_timestamp_type(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report['timestamp'] = True
        self.check_report(report, 'bad-timestamp')

    def test_bad_generated_by_type(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report['generatedBy'] = True
        self.check_report(report, 'bad-generated-by')

    def test_bad_provenance_type(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report['provenance'] = True
        self.check_report(report, 'bad-provenance')

    def test_bad_insights_type(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report['insights'] = True
        self.check_report(report, 'bad-insights')

    def test_bad_baseline_type(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report['baseline'] = True
        self.check_report(report, 'bad-baseline')

    def test_bad_extra_type(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report['extra'] = True
        self.check_report(report, 'bad-extra')

    def test_missing_results(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        del report["results"]
        self.check_report(report, 'missing-results')

    def test_bad_results_type(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report["results"] = []
        self.check_report(report, 'bad-results')

    def test_unknown_results(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        results["nope"] = 1
        self.check_report(report, 'unknown-results:nope')

    def test_missing_tool(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        del results["tool"]
        self.check_report(report, 'missing-tool')

    def test_bad_tool_type(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        results["tool"] = []
        self.check_report(report, 'bad-tool')

    def test_unknown_tool(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        tool["nope"] = 1
        self.check_report(report, 'unknown-tool:nope')

    def test_missing_tool_name(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        del tool["name"]
        self.check_report(report, 'missing-tool-name')

    def test_empty_tool_name(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        tool["name"] = ""
        self.check_report(report, 'bad-tool-name')

    def test_space_tool_name(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        tool["name"] = " "
        self.check_report(report, None)

    def test_bad_tool_version(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        tool["version"] = True
        self.check_report(report, 'bad-tool-version')

    def test_empty_tool_version(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        tool["version"] = ""
        self.check_report(report, None)

    def test_bad_tool_extra(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        tool["extra"] = True
        self.check_report(report, 'bad-tool-extra')

    def test_missing_summary_tests(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        del summary['tests']
        self.check_report(report, 'missing-summary-tests')

    def test_bad_summary_tests_negative(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary['tests'] = -1
        self.check_report(report, 'bad-summary-tests')

    def test_bad_summary_tests_float(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary['tests'] = 1.5
        self.check_report(report, 'bad-summary-tests')

    def test_bad_summary_tests_bool(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary['tests'] = True
        self.check_report(report, 'bad-summary-tests')

    def test_missing_summary_passed(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        del summary['passed']
        self.check_report(report, 'missing-summary-passed')

    def test_bad_summary_passed_negative(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary['passed'] = -1
        self.check_report(report, 'bad-summary-passed')

    def test_bad_summary_passed_float(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary['passed'] = 1.5
        self.check_report(report, 'bad-summary-passed')

    def test_bad_summary_passed_bool(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary['passed'] = True
        self.check_report(report, 'bad-summary-passed')

    def test_missing_summary_failed(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        del summary['failed']
        self.check_report(report, 'missing-summary-failed')

    def test_bad_summary_failed_negative(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary['failed'] = -1
        self.check_report(report, 'bad-summary-failed')

    def test_bad_summary_failed_float(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary['failed'] = 1.5
        self.check_report(report, 'bad-summary-failed')

    def test_bad_summary_failed_bool(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary['failed'] = True
        self.check_report(report, 'bad-summary-failed')

    def test_missing_summary_skipped(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        del summary['skipped']
        self.check_report(report, 'missing-summary-skipped')

    def test_bad_summary_skipped_negative(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary['skipped'] = -1
        self.check_report(report, 'bad-summary-skipped')

    def test_bad_summary_skipped_float(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary['skipped'] = 1.5
        self.check_report(report, 'bad-summary-skipped')

    def test_bad_summary_skipped_bool(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary['skipped'] = True
        self.check_report(report, 'bad-summary-skipped')

    def test_missing_summary_pending(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        del summary['pending']
        self.check_report(report, 'missing-summary-pending')

    def test_bad_summary_pending_negative(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary['pending'] = -1
        self.check_report(report, 'bad-summary-pending')

    def test_bad_summary_pending_float(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary['pending'] = 1.5
        self.check_report(report, 'bad-summary-pending')

    def test_bad_summary_pending_bool(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary['pending'] = True
        self.check_report(report, 'bad-summary-pending')

    def test_missing_summary_other(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        del summary['other']
        self.check_report(report, 'missing-summary-other')

    def test_bad_summary_other_negative(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary['other'] = -1
        self.check_report(report, 'bad-summary-other')

    def test_bad_summary_other_float(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary['other'] = 1.5
        self.check_report(report, 'bad-summary-other')

    def test_bad_summary_other_bool(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary['other'] = True
        self.check_report(report, 'bad-summary-other')

    def test_missing_summary_start(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        del summary['start']
        self.check_report(report, 'missing-summary-start')

    def test_missing_summary_stop(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        del summary['stop']
        self.check_report(report, 'missing-summary-stop')

    def test_bad_summary_start_float(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary["start"] = 0.5
        self.check_report(report, 'bad-summary-start')

    def test_bad_summary_stop_bool(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary["stop"] = True
        self.check_report(report, 'bad-summary-stop')

    def test_negative_timestamps(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary["start"] = -2; summary["stop"] = -1
        self.check_report(report, None)

    def test_stop_equal_start(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary["stop"] = summary["start"]
        self.check_report(report, None)

    def test_stop_before_start(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary["stop"] = -1
        self.check_report(report, 'stop-before-start')

    def test_bad_summary_flaky_negative(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary["flaky"] = -1
        self.check_report(report, 'bad-summary-flaky')

    def test_bad_summary_flaky_bool(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary["flaky"] = True
        self.check_report(report, 'bad-summary-flaky')

    def test_summary_flaky_zero(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary["flaky"] = 0
        self.check_report(report, None)

    def test_bad_summary_suites_negative(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary["suites"] = -1
        self.check_report(report, 'bad-summary-suites')

    def test_summary_suites_zero(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary["suites"] = 0
        self.check_report(report, None)

    def test_bad_summary_duration_float(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary["duration"] = 0.5
        self.check_report(report, 'bad-summary-duration')

    def test_summary_duration_negative(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary["duration"] = -1
        self.check_report(report, None)

    def test_bad_summary_extra(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary["extra"] = True
        self.check_report(report, 'bad-summary-extra')

    def test_unknown_summary(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary["nope"] = 1
        self.check_report(report, 'unknown-summary:nope')

    def test_missing_summary(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        del results["summary"]
        self.check_report(report, 'missing-summary')

    def test_bad_summary_type(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        results["summary"] = []
        self.check_report(report, 'bad-summary')

    def test_missing_tests(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        del results["tests"]
        self.check_report(report, 'missing-tests')

    def test_bad_tests_type(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        results["tests"] = {}
        self.check_report(report, 'bad-tests')

    def test_bad_environment(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        results["environment"] = True
        self.check_report(report, 'bad-environment')

    def test_bad_errors(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        results["errors"] = True
        self.check_report(report, 'bad-errors')

    def test_bad_results_extra(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        results["extra"] = True
        self.check_report(report, 'bad-results-extra')

    def test_count_mismatch(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary["tests"] = 2
        self.check_report(report, 'count-mismatch')

    def test_empty_tests(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        results["tests"] = []; summary["tests"] = 0
        self.check_report(report, None)

    def test_bad_test_element(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        results["tests"][0] = True
        self.check_report(report, 'bad-test:0')

    def test_unknown_test(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test["nope"] = 1
        self.check_report(report, 'unknown-test:0:nope')

    def test_missing_test_name(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        del test["name"]
        self.check_report(report, 'missing-test-name:0')

    def test_empty_test_name(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test["name"] = ""
        self.check_report(report, 'bad-test-name:0')

    def test_space_test_name(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test["name"] = " "
        self.check_report(report, None)

    def test_missing_test_status(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        del test["status"]
        self.check_report(report, 'missing-test-status:0')

    def test_bad_test_status(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test["status"] = "bad"
        self.check_report(report, 'bad-test-status:0')

    def test_status_passed(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test["status"] = 'passed'
        self.check_report(report, None)

    def test_status_failed(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test["status"] = 'failed'
        self.check_report(report, None)

    def test_status_skipped(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test["status"] = 'skipped'
        self.check_report(report, None)

    def test_status_pending(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test["status"] = 'pending'
        self.check_report(report, None)

    def test_status_other(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test["status"] = 'other'
        self.check_report(report, None)

    def test_missing_test_duration(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        del test["duration"]
        self.check_report(report, 'missing-test-duration:0')

    def test_bad_test_duration_float(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test["duration"] = 1.5
        self.check_report(report, 'bad-test-duration:0')

    def test_bad_test_duration_bool(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test["duration"] = True
        self.check_report(report, 'bad-test-duration:0')

    def test_negative_test_duration(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test["duration"] = -1
        self.check_report(report, None)

    def test_bad_test_flaky(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test["flaky"] = 1
        self.check_report(report, 'bad-test-flaky:0')

    def test_flaky_true_on_failed(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test["status"] = "failed"; test["flaky"] = True
        self.check_report(report, None)

    def test_bad_test_extra(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test["extra"] = True
        self.check_report(report, 'bad-test-extra:0')

    def test_extra_arbitrary(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test["extra"] = {"arbitrary": [None, 1]}
        self.check_report(report, None)

    def test_second_test_bad(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        results["tests"].append({"name": "", "status": "passed", "duration": 1}); summary["tests"] = 2
        self.check_report(report, 'bad-test-name:1')

    def test_priority_unknown_root(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report["nope"] = 1; del report["reportFormat"]
        self.check_report(report, 'unknown-root:nope')

    def test_priority_environment_before_count(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        results["environment"] = True; summary["tests"] = 2
        self.check_report(report, 'bad-environment')

    def test_priority_unknown_summary_before_stop(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        summary["nope"] = 1; summary["stop"] = -1
        self.check_report(report, 'unknown-summary:nope')

    def test_priority_results_extra_before_count(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        results["extra"] = True; summary["tests"] = 2
        self.check_report(report, 'bad-results-extra')

    def test_bad_optional_id(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['id'] = True
        self.check_report(report, 'bad-test-id:0')

    def test_bad_optional_testId(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['testId'] = True
        self.check_report(report, 'bad-test-test-id:0')

    def test_bad_optional_executionId(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['executionId'] = True
        self.check_report(report, 'bad-test-execution-id:0')

    def test_bad_optional_attemptId(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['attemptId'] = True
        self.check_report(report, 'bad-test-attempt-id:0')

    def test_bad_optional_description(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['description'] = True
        self.check_report(report, 'bad-test-description:0')

    def test_bad_optional_start(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['start'] = True
        self.check_report(report, 'bad-test-start:0')

    def test_bad_optional_stop(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['stop'] = True
        self.check_report(report, 'bad-test-stop:0')

    def test_bad_optional_suite(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['suite'] = True
        self.check_report(report, 'bad-test-suite:0')

    def test_bad_optional_message(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['message'] = True
        self.check_report(report, 'bad-test-message:0')

    def test_bad_optional_trace(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['trace'] = True
        self.check_report(report, 'bad-test-trace:0')

    def test_bad_optional_assertionFailures(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['assertionFailures'] = True
        self.check_report(report, 'bad-test-assertion-failures:0')

    def test_bad_optional_snippet(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['snippet'] = True
        self.check_report(report, 'bad-test-snippet:0')

    def test_bad_optional_ai(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['ai'] = True
        self.check_report(report, 'bad-test-ai:0')

    def test_bad_optional_line(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['line'] = True
        self.check_report(report, 'bad-test-line:0')

    def test_bad_optional_rawStatus(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['rawStatus'] = True
        self.check_report(report, 'bad-test-raw-status:0')

    def test_bad_optional_tags(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['tags'] = True
        self.check_report(report, 'bad-test-tags:0')

    def test_bad_optional_labels(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['labels'] = True
        self.check_report(report, 'bad-test-labels:0')

    def test_bad_optional_type(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['type'] = True
        self.check_report(report, 'bad-test-type:0')

    def test_bad_optional_filePath(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['filePath'] = True
        self.check_report(report, 'bad-test-file-path:0')

    def test_bad_optional_retries(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['retries'] = True
        self.check_report(report, 'bad-test-retries:0')

    def test_bad_optional_retryAttempts(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['retryAttempts'] = True
        self.check_report(report, 'bad-test-retry-attempts:0')

    def test_bad_optional_stdout(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['stdout'] = True
        self.check_report(report, 'bad-test-stdout:0')

    def test_bad_optional_stderr(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['stderr'] = True
        self.check_report(report, 'bad-test-stderr:0')

    def test_bad_optional_threadId(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['threadId'] = True
        self.check_report(report, 'bad-test-thread-id:0')

    def test_bad_optional_browser(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['browser'] = True
        self.check_report(report, 'bad-test-browser:0')

    def test_bad_optional_device(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['device'] = True
        self.check_report(report, 'bad-test-device:0')

    def test_bad_optional_screenshot(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['screenshot'] = True
        self.check_report(report, 'bad-test-screenshot:0')

    def test_bad_optional_attachments(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['attachments'] = True
        self.check_report(report, 'bad-test-attachments:0')

    def test_bad_optional_parameters(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['parameters'] = True
        self.check_report(report, 'bad-test-parameters:0')

    def test_bad_optional_steps(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['steps'] = True
        self.check_report(report, 'bad-test-steps:0')

    def test_bad_optional_insights(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test['insights'] = True
        self.check_report(report, 'bad-test-insights:0')

    def test_id_not_uuid(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test["id"] = "not-a-uuid"
        self.check_report(report, None)

    def test_retries_zero(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        test["retries"] = 0
        self.check_report(report, None)

    def test_usage_no_args(self):
        out, err = io.StringIO(), io.StringIO()
        self.assertEqual(run([], lambda path: b"", out, err), 2)
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(err.getvalue(), "usage: ctrf-report-check FILE\n")

    def test_usage_extra_arg(self):
        out, err = io.StringIO(), io.StringIO()
        self.assertEqual(run(["checker", "a", "b"], lambda path: b"", out, err), 2)
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(err.getvalue(), "usage: ctrf-report-check FILE\n")

    def test_unreadable_missing(self):
        def read(path):
            raise FileNotFoundError()
        out, err = io.StringIO(), io.StringIO()
        self.assertEqual(run(["checker", "path"], read, out, err), 2)
        self.assertEqual(out.getvalue(), "fail: unreadable\n")
        self.assertEqual(err.getvalue(), "")

    def test_unreadable_directory(self):
        def read(path):
            raise IsADirectoryError()
        out, err = io.StringIO(), io.StringIO()
        self.assertEqual(run(["checker", "path"], read, out, err), 2)
        self.assertEqual(out.getvalue(), "fail: unreadable\n")
        self.assertEqual(err.getvalue(), "")

    def test_nan(self):
        self.check_data(b'NaN', 'not-json')

    def test_infinity(self):
        self.check_data(b'Infinity', 'not-json')

    def test_neg_infinity(self):
        self.check_data(b'-Infinity', 'not-json')

    def test_nan_nested(self):
        self.check_data(b'{"extra": [NaN]}', 'not-json')

    def test_unknown_root_newline(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report["a\nb"] = 1
        self.check_report(report, 'unknown-root:"a\\nb"')

    def test_unknown_root_surrogate(self):
        report = copy.deepcopy(BASE)
        results = report["results"]
        tool = results["tool"]
        summary = results["summary"]
        test = results["tests"][0]
        report["\ud800"] = 1
        self.check_report(report, 'unknown-root:"\\ud800"')

    def test_pyproject_restricts_package_discovery(self):
        import os
        from pathlib import Path
        pyproject = Path(__file__).resolve().parent.parent / 'pyproject.toml'
        text = pyproject.read_text(encoding='utf-8')
        self.assertIn('[tool.setuptools.packages.find]', text)
        self.assertIn('include = ["ctrf_report_check*"]', text)
        try:
            from setuptools.config.pyprojecttoml import apply_configuration
            from setuptools.dist import Distribution
        except ImportError:
            return
        dist = Distribution({'name': 'ctrf-report-check'})
        old_cwd = Path.cwd()
        try:
            os.chdir(pyproject.parent)
            apply_configuration(dist, pyproject)
            self.assertEqual(dist.packages, ['ctrf_report_check'])
        finally:
            os.chdir(old_cwd)

