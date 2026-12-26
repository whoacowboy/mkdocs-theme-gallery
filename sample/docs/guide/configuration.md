# Configuration

Everything Kestrel knows comes from `kestrel.toml`.

## Settings

The optional `[settings]` table changes how all tasks run.

| Key         | Type    | Default | Description                               |
| ----------- | ------- | ------- | ----------------------------------------- |
| `shell`     | string  | `sh`    | Shell used to run each command            |
| `jobs`      | integer | `4`     | How many tasks may run at once            |
| `fail_fast` | boolean | `false` | Stop at the first failure                 |
| `env_file`  | string  | none    | A file of `KEY=value` lines to load       |

```toml
[settings]
jobs = 8
fail_fast = true
env_file = ".env"
```

## Tasks

Each task is a table under `tasks`.

`run`
:   The command to run. Required.

`needs`
:   A list of tasks that must succeed first.

`inputs`
:   File patterns. When none have changed since the last success, the task is
    skipped.

### Skipping work

```toml
[tasks.docs]
run = "mkdocs build"
inputs = ["docs/**/*.md", "mkdocs.yml"]
```

```text
$ kestrel run docs
docs  skipped  (inputs unchanged)
```

!!! danger "Secrets"
    Values loaded from `env_file` are passed to every task. Do not point it at
    a file that holds credentials you would not give to all of them.

## Precedence

Settings are resolved in this order, later entries winning:

1. Built-in defaults
2. The `[settings]` table
3. Environment variables that start with `KESTREL_`
4. Command-line flags

#### A note on paths

Relative paths are resolved from the directory that holds `kestrel.toml`, not
from the directory you run the command in.
