# Getting started

This page walks through installing Kestrel and running a task.

## Requirements

Kestrel needs Python 3.10 or newer. It has no other dependencies.

## Install

```bash
pip install kestrel-runner
kestrel --version
```

!!! tip
    Install into a virtual environment so the `kestrel` command follows the
    project and not the machine.

## Create a task file

Put a `kestrel.toml` at the root of your project:

```toml
[tasks.lint]
description = "Check code style"
run = "ruff check ."

[tasks.test]
description = "Run the test suite"
run = "pytest -q"
needs = ["lint"]
```

## Run it

```bash
$ kestrel run test
lint  ok  0.8s
test  ok  4.1s
```

Kestrel runs `lint` first because `test` needs it. A task that already ran in
the same invocation is never run twice.

### Exit codes

| Code | Meaning                              |
| ---- | ------------------------------------ |
| `0`  | Every task succeeded                 |
| `1`  | A task failed                        |
| `2`  | The task file could not be read      |
| `3`  | A dependency cycle was found         |

!!! warning
    A failed task stops everything that depends on it. Unrelated tasks still
    run unless you pass `--fail-fast`.

## Next steps

Continue with [configuration](guide/configuration.md) or see the
[command reference](reference/cli.md).
