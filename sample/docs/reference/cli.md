# Command reference

## kestrel run

```text
kestrel run [OPTIONS] TASK...
```

Runs one or more tasks and everything they need.

| Option            | Description                                  |
| ----------------- | -------------------------------------------- |
| `-j`, `--jobs N`  | Run up to `N` tasks at once                  |
| `--fail-fast`     | Stop at the first failure                    |
| `--force`         | Ignore `inputs` and run every task           |
| `--dry-run`       | Print what would run, then exit              |

## kestrel list

```text
kestrel list [--json]
```

Prints each task with its description.

```text
$ kestrel list
lint   Check code style
test   Run the test suite
build  Build the package
```

## kestrel graph

```text
kestrel graph [TASK]
```

Prints the dependency graph, for one task or for all of them.

```text
build
├── lint
└── test
    └── lint
```

## kestrel watch

```text
kestrel watch TASK
```

Runs a task, then runs it again each time one of its `inputs` changes.

!!! note
    `watch` needs the task to declare `inputs`. Without them Kestrel has
    nothing to watch and exits with code `2`.
