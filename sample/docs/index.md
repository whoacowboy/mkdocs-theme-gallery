# Kestrel

<a href="../">&larr; Back to the theme gallery</a>

Kestrel is a small, fictional task runner. It exists only so that every MkDocs
theme in the gallery has the same realistic documentation to render: prose,
code, tables, notes, images and a navigation tree a few levels deep.

![Kestrel banner](img/banner.svg)

## Why Kestrel

- **One file.** Tasks live in a single `kestrel.toml` next to your code.
- **Fast starts.** Nothing is loaded until a task needs it.
- **Honest output.** Every run ends with what ran, what was skipped, and why.

!!! note
    Kestrel is not a real project. The commands on these pages are
    illustrative and will not work if you paste them into a terminal.

## A first task

Define a task, then run it by name:

```toml
[tasks.build]
run = "python -m build"
needs = ["lint", "test"]
```

```bash
$ kestrel run build
lint   ok   0.8s
test   ok   4.1s
build  ok   2.3s
```

## At a glance

| Command          | What it does                         | Since |
| ---------------- | ------------------------------------ | ----- |
| `kestrel run`    | Runs a task and everything it needs  | 0.1   |
| `kestrel list`   | Shows tasks and their descriptions   | 0.1   |
| `kestrel graph`  | Prints the dependency graph          | 0.4   |
| `kestrel watch`  | Re-runs a task when files change     | 0.6   |

## Where next

1. [Install Kestrel](getting-started.md) and run your first task.
2. Read about [configuration](guide/configuration.md).
3. Browse the [typography sampler](guide/elements.md) to judge a theme's details.

> A task runner should be boring. The interesting part is your project.
