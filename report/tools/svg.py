"""Small SVG drawing helpers used to build the report figures.

Everything is drawn on a fixed canvas; the resulting SVG files are converted to
PNG with rsvg-convert before they are embedded in the Word document.
"""

from __future__ import annotations

import html

INK = "#23272e"
MUTED = "#6b7280"
LINE = "#c9cfd6"
LIGHT = "#f4f6f8"
PAPER = "#ffffff"
BLUE = "#2f6fed"
BLUE_SOFT = "#e8efff"
TEAL = "#118a80"
TEAL_SOFT = "#e3f4f1"
GREEN = "#4f9d4f"
GREEN_SOFT = "#e7f2e4"
AMBER = "#d98b2b"
AMBER_SOFT = "#fbf0dd"
RED = "#c94f4f"
RED_SOFT = "#fbe7e7"
GREY = "#8b949e"
SANS = "Liberation Sans, DejaVu Sans, sans-serif"
MONO = "Liberation Mono, DejaVu Sans Mono, monospace"


def esc(value: str) -> str:
    return html.escape(str(value), quote=True)


def svg(width: int, height: int, body: str, background: str = PAPER) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">'
        "<defs>"
        '<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
        'markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{INK}"/>'
        "</marker>"
        '<marker id="arrow-blue" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
        'markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{BLUE}"/>'
        "</marker>"
        '<marker id="arrow-teal" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
        'markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{TEAL}"/>'
        "</marker>"
        '<marker id="arrow-red" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
        'markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{RED}"/>'
        "</marker>"
        "</defs>"
        f'<rect width="{width}" height="{height}" fill="{background}"/>'
        f"{body}</svg>"
    )


def rect(x, y, w, h, fill=PAPER, stroke=LINE, rx=10, sw=1.4, dash=None, opacity=None):
    style = f' stroke-dasharray="{dash}"' if dash else ""
    op = f' fill-opacity="{opacity}"' if opacity is not None else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="{sw}"{style}{op}/>'
    )


def line(x1, y1, x2, y2, stroke=INK, sw=2, dash=None, marker=None):
    style = f' stroke-dasharray="{dash}"' if dash else ""
    mk = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" '
        f'stroke-width="{sw}"{style}{mk}/>'
    )


def path(d, fill="none", stroke=INK, sw=2, dash=None, marker=None):
    style = f' stroke-dasharray="{dash}"' if dash else ""
    mk = f' marker-end="url(#{marker})"' if marker else ""
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{style}{mk}/>'


def text(x, y, value, size=22, fill=INK, weight="normal", anchor="start", font=SANS,
         italic=False, opacity=None):
    st = ' font-style="italic"' if italic else ""
    op = f' opacity="{opacity}"' if opacity is not None else ""
    return (
        f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" '
        f'font-weight="{weight}" text-anchor="{anchor}"{st}{op}>{esc(value)}</text>'
    )


def multiline(x, y, lines, size=20, fill=INK, weight="normal", anchor="start",
              line_height=None, font=SANS):
    lh = line_height or int(size * 1.35)
    parts = []
    for i, entry in enumerate(lines):
        parts.append(text(x, y + i * lh, entry, size=size, fill=fill, weight=weight,
                          anchor=anchor, font=font))
    return "".join(parts)


def rect_text(x, y, w, h, title, lines=(), fill=PAPER, stroke=LINE, title_size=22,
              body_size=18, rx=10, title_color=INK, body_color=MUTED):
    out = [rect(x, y, w, h, fill=fill, stroke=stroke, rx=rx)]
    if lines:
        lh = 21
        title_h = 26
        body_h = (len(lines) - 1) * lh + body_size
        total = title_h + 8 + body_h
        top = y + max(2, (h - total) / 2)
        out.append(text(x + w / 2, top + 20, title, size=title_size, weight="bold",
                        anchor="middle", fill=title_color))
        out.append(multiline(x + w / 2, top + title_h + 8 + body_size, lines,
                             size=body_size, fill=body_color, anchor="middle",
                             line_height=lh))
    else:
        out.append(text(x + w / 2, y + h / 2 + title_size * 0.35, title,
                        size=title_size, weight="bold", anchor="middle",
                        fill=title_color))
    return "".join(out)


def ellipse(cx, cy, rx, ry, fill=PAPER, stroke=INK, sw=1.6, dash=None):
    style = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="{sw}"{style}/>'
    )


def circle(cx, cy, r, fill=PAPER, stroke=INK, sw=1.6):
    return (
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" stroke="{stroke}" '
        f'stroke-width="{sw}"/>'
    )


def diamond(cx, cy, w, h, fill=AMBER_SOFT, stroke=AMBER, sw=1.6):
    pts = f"{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}"
    return f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def arrow(x1, y1, x2, y2, stroke=INK, sw=2, dash=None, marker="arrow"):
    return line(x1, y1, x2, y2, stroke=stroke, sw=sw, dash=dash, marker=marker)


def elbow(points, stroke=INK, sw=2, marker="arrow", dash=None):
    """Orthogonal polyline with an arrow at the last point."""
    d = f"M {points[0][0]} {points[0][1]}"
    for x, y in points[1:]:
        d += f" L {x} {y}"
    return path(d, stroke=stroke, sw=sw, marker=marker, dash=dash)


def label_arrow(x, y, value, size=16, fill=MUTED, anchor="start"):
    return text(x, y, value, size=size, fill=fill, anchor=anchor)


def title_block(x, y, title, subtitle=None):
    out = [text(x, y, title, size=30, weight="bold")]
    if subtitle:
        out.append(text(x, y + 30, subtitle, size=18, fill=MUTED))
    return "".join(out)
