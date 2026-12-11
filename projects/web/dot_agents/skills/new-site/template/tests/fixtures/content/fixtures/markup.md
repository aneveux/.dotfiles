---
title: Markup fixture
aliases: [/fixtures/old-markup/]
---

Test page of the fixtures build (tests/conftest.py), never published: Markdown that renders
markup of its own, for the checks to read. Hugo writes a redirect stub at the alias above.

```python
def greet(name: str) -> str:
    # A comment, a string and a number, for the highlighting classes.
    return f"Hello, {name}! " * 3
```

```
A fenced block without a language, with a line long enough to scroll sideways on a phone screen.
```

| Left | Centre | Right | A heading long enough | To scroll the table sideways |
| :--- | :---: | ---: | --- | --- |
| one | two | 3 | on a phone screen | at 320 pixels wide |
| four | five | 6 | inside its own region | not the page |
