import re

from django.utils.html import format_html, format_html_join

HEADING = re.compile(r"^(#{1,6})[ \t]+(.+)$")
BULLET = re.compile(r"^[-*+][ \t]+(.+)$")
INLINE_CODE = re.compile(r"`([^`\n]+)`")


def inline(text):
    parts = INLINE_CODE.split(text)
    fragments = [
        format_html("<code>{}</code>", part) if index % 2 else format_html("{}", part)
        for index, part in enumerate(parts)
    ]
    return format_html_join("", "{}", ((part,) for part in fragments))


def render_readme(text):
    """Render a Markdown subset. All repository text is escaped by Django."""
    blocks = []
    paragraph = []
    items = []
    code = None

    def flush():
        if paragraph:
            blocks.append(format_html("<p>{}</p>", inline(" ".join(paragraph))))
            paragraph.clear()
        if items:
            content = format_html_join("", "<li>{}</li>", ((inline(item),) for item in items))
            blocks.append(format_html("<ul>{}</ul>", content))
            items.clear()

    for line in text.splitlines():
        if code is not None:
            if line.strip() == "```":
                blocks.append(format_html("<pre><code>{}</code></pre>", "\n".join(code)))
                code = None
            else:
                code.append(line)
        elif line.startswith("```"):
            flush()
            code = []
        elif match := HEADING.fullmatch(line):
            flush()
            level = min(6, len(match[1]) + 2)
            blocks.append(format_html(f"<h{level}>{{}}</h{level}>", inline(match[2])))
        elif match := BULLET.fullmatch(line):
            if paragraph:
                flush()
            items.append(match[1])
        elif line.strip():
            if items:
                flush()
            paragraph.append(line)
        else:
            flush()
    flush()
    if code is not None:
        blocks.append(format_html("<pre><code>{}</code></pre>", "\n".join(code)))
    return format_html_join("\n", "{}", ((block,) for block in blocks))
