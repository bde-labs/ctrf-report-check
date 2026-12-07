# ctrf-report-check

A CTRF file is one JSON test report, and this tool checks that saved file without running the tests.

![Checks](https://github.com/bde-labs/ctrf-report-check/actions/workflows/checks.yml/badge.svg)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen)
![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

```sh
uvx --from git+https://github.com/bde-labs/ctrf-report-check ctrf-report-check samples/clean.json
pipx install git+https://github.com/bde-labs/ctrf-report-check
python3 -B -m ctrf_report_check samples/clean.json
```

The clean sample prints `ok`. Checking `samples/bad-report-format.json` prints `fail: bad-report-format`.

## What it checks

The checker validates the supported report fields, required summary counts, test count, and summary start and stop order. It reports the first problem it finds. A valid report exits 0, an invalid report exits 1, and a usage or read error exits 2.

## Scope and non-goals

The tool reads one saved JSON report offline. It does not run tests, fetch a schema, inspect nested data, validate UUIDs or timestamps as formats, or check insight formulas and baseline comparisons. It does not read referenced files or support XML reports.

## Contributing

Issues, fixtures, and pull requests are welcome. Please use the [issue tracker](https://github.com/bde-labs/ctrf-report-check/issues) and run `bash check` before submitting changes.

Report bugs or request checks at https://github.com/bde-labs/ctrf-report-check/issues. Ask questions and share fixtures at https://github.com/bde-labs/ctrf-report-check/discussions.
