# Typography sampler

This page shows the elements a theme has to style, one after another.

## Headings

### Third level

#### Fourth level

##### Fifth level

###### Sixth level

## Inline text

Plain text with **strong emphasis**, *emphasis*, `inline code`, a
[link to the home page](../index.md) and an
[external link](https://www.mkdocs.org/). Keyboard input such as
<kbd>Ctrl</kbd> + <kbd>C</kbd> is written with raw HTML.

## Lists

- An unordered item
- Another item
    - A nested item
    - A second nested item
- A final item

1. First step
2. Second step
    1. A nested step
    2. Another nested step
3. Third step

## Block quote

> Documentation is a love letter that you write to your future self.
>
> — a paraphrase of Damian Conway

## Code

```python
from dataclasses import dataclass, field


@dataclass
class Task:
    """A single unit of work."""

    name: str
    run: str
    needs: list[str] = field(default_factory=list)

    def ready(self, done: set[str]) -> bool:
        return all(dep in done for dep in self.needs)
```

```json
{
  "task": "build",
  "status": "ok",
  "seconds": 2.3
}
```

## Table

| Theme feature | Left aligned | Centered | Right aligned |
| :------------ | :----------- | :------: | ------------: |
| Search        | yes          |   yes    |            12 |
| Dark mode     | sometimes    |    no    |             3 |
| Table of contents | yes      |   yes    |            48 |

## Admonitions

!!! note
    A note gives extra context.

!!! tip "A custom title"
    A tip suggests a better way.

!!! warning
    A warning says something may go wrong.

!!! danger
    A danger notice says something will go wrong.

## Definition list

Task
:   A named command with optional dependencies.

Graph
:   The tasks and the `needs` links between them.

## Image

![Kestrel banner](../img/banner.svg)

## Footnote

Kestrel resolves the graph before it runs anything.[^1]

[^1]: This is how cycles are reported before any command starts.

---

A horizontal rule sits above this line.
