"""The one-sentence answer at the top of the results."""

from html import escape

from components.page import html, notice


def render(sentence: str, short_period: str | None) -> None:
    """sentence comes from optimizer.narrative and is shown as it is (hard line 2)."""
    html(
        '<div class="po-answer"><span class="po-answer__label">What this period shows</span>'
        f'<p class="po-answer__text">{escape(sentence)}</p></div>'
    )
    if short_period:
        notice(short_period, kind="info")
