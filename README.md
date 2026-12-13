# prompt-eval-runner

prompt-eval-runner runs prompt cases against a deterministic local stub and grades the replies, so prompt changes can be checked without calling a hosted model. Cases live in an INI file and one scorer decides pass or fail for each reply.

```console
$ evalrun cases.ini --scorer exact
PASS greet expected='hello' actual='hello'
FAIL json_mode expected='{"ok": true}' actual='{"ok":true}'
PASS refund expected='30 days' actual='30 days'

2 passed, 1 failed
```

## Install

The package targets Python 3.11 and has no runtime dependencies.

```console
git clone https://github.com/gbrxwer/prompt-eval-runner
cd prompt-eval-runner
python -m evalrun.cli cases.ini --scorer exact
```

## Case file format

Each section is one case. `prompt` and `expected` are required. `stub` pins the reply the local stub should return, and `tags` is free-form metadata used for filtering later.

```ini
[greet]
prompt = Say hello in one word
expected = hello
stub = hello
tags = smoke

[json_mode]
prompt = Return {"ok": true}
expected = {"ok": true}
stub = {"ok":true}
tags = format, strict
```

## Scorers

| name | behaviour |
| --- | --- |
| exact | byte-for-byte match, the default |
| exact-normalized | trims, collapses whitespace, case folds |
| contains | expected text appears in the reply |
| prefix | reply starts with the expected text |

Pass `--scorer` to choose one, or run `--list-scorers` to print the current registry.

## Recording runs

`--db runs.sqlite` writes one row per run plus one row per case. Tables are created on first use.

```console
$ evalrun cases.ini --scorer exact-normalized --db runs.sqlite
$ sqlite3 runs.sqlite 'select source, scorer, passed, failed from runs'
cases.ini|exact-normalized|2|0
```

## Project layout

```text
evalrun/cases.py    parse INI case files
evalrun/scoring.py  scorer registry
evalrun/runner.py   stub model, suite loop, sqlite writer
evalrun/cli.py      argument parsing and output
tests/              unittest coverage
```

## Development

Run the suite with the standard library test runner; no extra tooling is required.

```console
python -m unittest discover -s tests -v
```

## Limitations

The stub is deterministic and does not model real generations, so these runs catch scoring and parsing regressions rather than prompt quality. Replies are compared as plain text; token accounting and streaming are out of scope.

## License

MIT, see LICENSE.
