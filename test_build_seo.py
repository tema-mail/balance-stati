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
