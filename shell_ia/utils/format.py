from rich.markup import escape


def style_text(text: str, tags: str) -> str:
    if not text:
        return ""

    return f"[{tags}]{escape(text)}[/]"
