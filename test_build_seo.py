from pathlib import Path

from build import lint, page, parse, render


def article(number):
    path = next(Path("stati").glob(f"{number}-*.md"))
    meta, blocks = parse(path)
    return path, meta, blocks


def test_december_article_has_h3_and_image_alts():
    path, meta, blocks = article(36)
    errors, _ = lint(path, meta, blocks)
    assert not errors
    p1, p2, _ = render(meta, blocks, preview=True)
    assert p1.count("<img") == 1
    assert p2.count("<img") == 3
    assert meta["alt0"] in p1
    assert meta["alt1"] in p2
    assert "<h3>Как измерить свою отправную точку</h3>" in p2


def test_tilda_render_uses_accessible_background_images():
    _, meta, blocks = article(36)
    slug = meta["slug"]
    cdn = {f"{slug}-{i}": f"https://cdn.example/{i}.jpg" for i in range(4)}
    p1, p2, _ = render(meta, blocks, cdn=cdn)
    html = p1 + p2
    assert "<img" not in html
    assert html.count('role="img"') == 4
    for i in range(4):
        assert f'aria-label="{meta[f"alt{i}"]}"' in html
    legacy = render(meta, blocks)
    assert "<img" not in legacy[0] + legacy[1]


def test_preview_contains_title_description_and_keywords():
    _, meta, blocks = article(36)
    p1, p2, sections = render(meta, blocks, preview=True)
    html = page(meta, p1, p2, blocks, sections)
    assert f"<title>{meta['title']}</title>" in html
    assert meta["description"] in html
    assert meta["klyuchi"] in html


def test_club_specific_layout_and_neutral_headings():
    _, meta, blocks = article(36)
    p1, p2, _ = render(meta, blocks, preview=True)
    html = p1 + p2
    assert p1.count("<div") == p1.count("</div>")
    assert p2.count("<div") == p2.count("</div>")
    assert "Выбрать клуб" not in html
    assert 'class="facts"' not in html
    assert "hero__actions" not in html
    assert p2.count('class="foot__club"') == 1
    assert 'href="https://balance-fit.ru/abricosovo">Записаться в клуб</a>' in p1
    assert 'href="https://balance-fit.ru/abricosovo">Гостевой визит</a>' in p2
    css = Path("theme/custom.css").read_text(encoding="utf8")
    assert ".bal-page h1,.bal-page h2,.bal-page h3" in css
    assert ".bal-page .sec h2 a{color:var(--text)}" in css
    assert ".bal-page .sec--warn h2{color:var(--text)}" in css
    assert ".bal-page .sec--price h2{color:var(--text)}" in css
