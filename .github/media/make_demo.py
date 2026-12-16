"""Render .github/media/demo.gif: a typed REPL session searching the Python stdlib's docstrings.

Every output line comes from really executing the shown code, nothing is hardcoded.
Run from the repo root:  uv run --with pillow .github/media/make_demo.py
"""

import contextlib
import io
import pathlib

from PIL import Image, ImageDraw, ImageFont

SESSION = [
    'from psse import SearchEngine',
    'import ast, pathlib',
    'stdlib = pathlib.Path(ast.__file__).parent',
    'docs = {p.stem: ast.get_docstring(ast.parse(p.read_text())) or ""\n        for p in stdlib.glob("*.py")}',
    'engine = SearchEngine()',
    'engine.bulk_index(docs)',
    'len(engine)',
    'list(engine.search("parse command line options", limit=3))',
    'list(engine.search("send email", limit=2))',
]

W, FONT_SIZE, LINE_H, PAD, BAR_H = 960, 18, 28, 32, 44
BG, BAR, DIM, WHITE, ORANGE, GREEN = "#0c0c0c", "#1a1a1a", "#8a8a8a", "#e6e6e6", "#ff8c42", "#7ee787"
FONT = ImageFont.truetype("DejaVuSansMono.ttf", FONT_SIZE)
TITLE_FONT = ImageFont.truetype("DejaVuSansMono.ttf", 18)
OUT = pathlib.Path(__file__).with_name("demo.gif")


def run_session():
    """Yield (prompt, typed, outputs) as a real REPL would show them."""
    ns: dict = {}
    yield "$ ", "uvx --with psse python -q", []
    for src in SESSION:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exec(compile(src + "\n", "<demo>", "single"), ns)
        first, *rest = src.split("\n")
        yield ">>> ", first, []
        for line in rest:
            yield "... ", line, []
        yield None, None, buf.getvalue().splitlines()


def render(lines, cursor):
    """lines: [(segments)], each segment (text, color). Draw the terminal with a block cursor."""
    h = BAR_H + PAD + LINE_H * 16 + PAD // 2
    img = Image.new("RGB", (W, h), BG)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, BAR_H), fill=BAR)
    for i, x in enumerate((26, 48, 70)):
        d.ellipse((x - 6, 16, x + 6, 28), fill="#3a3a3a")
    d.text((W // 2, BAR_H // 2), "psse demo", font=TITLE_FONT, fill="#6e6e6e", anchor="mm")
    y = BAR_H + PAD
    for segments in lines:
        x = PAD
        for text, color in segments:
            d.text((x, y), text, font=FONT, fill=color)
            x += FONT.getlength(text)
        y += LINE_H
    if cursor:
        x = PAD + sum(FONT.getlength(t) for t, _ in lines[-1])
        y -= LINE_H
        d.rectangle((x + 2, y + 2, x + 12, y + FONT_SIZE + 4), fill=WHITE)
    return img


def main():
    frames, durations, lines = [], [], []

    def snap(ms, cursor=True):
        frames.append(render(lines, cursor))
        durations.append(ms)

    for prompt, typed, outputs in run_session():
        if prompt is None:  # outputs of the statement just entered
            lines.extend([(o, GREEN)] for o in outputs)
            if outputs:
                snap(700, cursor=False)
            continue
        color = ORANGE if prompt == "$ " else DIM
        lines.append([(prompt, color)])
        snap(350)
        for i in range(0, len(typed), 3):  # ponytail: 3 chars per frame keeps the GIF small
            lines[-1] = [(prompt, color), (typed[: i + 3], WHITE)]
            snap(40)
        snap(250)
    lines.append([(">>> ", DIM)])
    snap(3500)

    # Shared palette from the final frame plus solid swatches, so small-area colors (orange $) survive.
    source = frames[-1].copy()
    for i, color in enumerate((BG, BAR, DIM, WHITE, ORANGE, GREEN)):
        source.paste(color, (i * 40, 0, i * 40 + 40, 40))
    palette = source.quantize(colors=64, dither=Image.Dither.NONE)
    frames = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True)
    print(f"{OUT}: {len(frames)} frames, {sum(durations) / 1000:.1f}s, {OUT.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
