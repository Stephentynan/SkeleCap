"""Build site/credits.html from DATA_CREDITS.md and DATA_POLICY.md, so the Credits & licensing tab never drifts from them.

    python3 build_site.py        # run from this folder; writes site/credits.html (the mybotsai.com copy; docs/ only redirects there)

Edit DATA_CREDITS.md or DATA_POLICY.md, then run this. Standard library only.
"""
import html
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")


def inline(text: str) -> str:
    """Escape, then turn [text](url) and *italic* into HTML. External links open safely."""
    out, pos = [], 0
    for m in LINK.finditer(text):
        out.append(html.escape(text[pos:m.start()]))
        u = m.group(2)
        u = {"DATA_CREDITS.md": "#credits", "DATA_POLICY.md": "#policy"}.get(u, u)
        url = html.escape(u, quote=True)
        out.append(f'<a href="{url}" rel="noopener">{html.escape(m.group(1))}</a>')
        pos = m.end()
    out.append(html.escape(text[pos:]))
    s = "".join(out)
    s = re.sub(r"\*\*([^*\n]+)\*\*", r"<strong>\1</strong>", s)
    return re.sub(r"\*([^*\n]+)\*", r"<em>\1</em>", s)


def parse_credits(md: str):
    """-> (intro paragraphs, [(section title, [rows])], closing line). Rows are (source, licence, credit) HTML cells."""
    intro, sections, closing, cur = [], [], "", None
    lines = md.splitlines()
    i = 0
    while i < len(lines):
        l = lines[i].rstrip()
        if l.startswith("## "):
            cur = (l[3:].strip(), [], [])
            sections.append(cur)
        elif l.startswith("|") and cur is not None:
            cells = [c.strip() for c in l.strip().strip("|").split("|")]
            if not (cells and set(cells[0]) <= set("-: ")) and cells[0] != "Source":
                cur[1].append(tuple(inline(c) for c in cells[:3]))
        elif l.strip() == "---":
            closing = " ".join(x.strip() for x in lines[i + 1:] if x.strip())
            break
        elif l.strip() and not l.startswith("#") and cur is None:
            intro.append(inline(l.strip()))
        elif l.strip() and not l.startswith("#") and cur is not None:
            cur[2].append(inline(l.strip()))
        i += 1
    return intro, sections, closing


def parse_policy(md: str):
    """-> list of (heading, html body) from DATA_POLICY.md (## sections)."""
    out, title, buf = [], None, []

    def flush():
        if title is not None:
            body, items = [], []
            for l in buf:
                l = l.strip()
                if re.match(r"^(\d+\.|-)\s", l):
                    items.append(inline(re.sub(r"^(\d+\.|-)\s+", "", l)))
                elif l:
                    if items:
                        body.append("<ul>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>"); items = []
                    body.append(f"<p>{inline(l)}</p>")
            if items:
                body.append("<ul>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>")
            out.append((title, "\n".join(body)))

    for l in md.splitlines():
        if l.startswith("## "):
            flush(); title, buf = l[3:].strip(), []
        elif title is not None:
            buf.append(l)
    flush()
    return out


def licence_badge(cell_html: str) -> str:
    return f'<span class="badge">{cell_html}</span>' if "<a" not in cell_html and len(cell_html) < 24 else cell_html


NAV = """<header class="site-header"><div class="bar">
  <a class="brand" href="index.html">Skele<span>Cap</span></a>
  <nav class="tabs" aria-label="Site">
    <a href="index.html"{home}>Home</a>
    <a href="credits.html"{credits}>Credits &amp; licensing</a>
  </nav>
</div></header>"""


def page() -> str:
    intro, sections, closing = parse_credits((HERE / "DATA_CREDITS.md").read_text(encoding="utf-8"))
    policy = parse_policy((HERE / "DATA_POLICY.md").read_text(encoding="utf-8"))
    total = sum(len(r) for _, r, _n in sections)
    pills = "".join(
        f'<button class="pill" type="button" data-sec="{i}" aria-pressed="false">{html.escape(t)} · {len(r)}</button>'
        for i, (t, r, _n) in enumerate(sections))
    tables = []
    for i, (title, rows, notes) in enumerate(sections):
        note = "".join(f"<p class='note'>{n}</p>" for n in notes)
        trs = "\n".join(
            f"<tr><td>{a}</td><td>{licence_badge(b)}</td><td>{c}</td></tr>" for a, b, c in rows)
        tables.append(
            f'<section class="sec" data-sec="{i}" aria-labelledby="s{i}"><h2 id="s{i}">{html.escape(title)}</h2>{note}'
            f'<div class="table-wrap"><table><thead><tr><th>Source</th><th>Licence</th><th>Credit</th></tr></thead>'
            f"<tbody>\n{trs}\n</tbody></table></div></section>")
    cards = "".join(
        f'<div class="card"><h3>{html.escape(t)}</h3>{b}</div>' for t, b in policy if t != "Questions")
    intro_html = "".join(f"<p class='note'>{p}</p>" for p in intro)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Credits &amp; licensing · SkeleCap</title>
<meta name="description" content="How SkeleCap treats training data, and the datasets, libraries and people we credit.">
<link rel="stylesheet" href="style.css">
</head>
<body>
{NAV.format(home="", credits=' aria-current="page"')}
<main>
  <h1>Credits &amp; licensing</h1>
  <p class="lede">How we treat data, and the people and projects that make SkeleCap possible.</p>

  <h2 id="policy">How we license and use data</h2>
  <div class="grid">{cards}</div>

  <h2 id="credits">Credits</h2>
  {intro_html}
  <div class="toolbar">
    <input class="search" id="q" type="search" placeholder="Search {total} sources, licences and authors" aria-label="Search credits">
    <span class="count" id="count" aria-live="polite">{total} sources</span>
  </div>
  <div class="pills" id="pills">{pills}</div>
  <div style="height:18px"></div>
  {"".join(tables)}
  <p class="empty" id="empty">Nothing matches that search.</p>

  <p class="callout">{inline(closing)}</p>

  <footer>© 2026 MyBotsAi, LLC. All rights reserved. · <a href="https://github.com/stephentynan/SkeleCap">GitHub</a> · <a href="mailto:mybotsai@gmail.com">mybotsai@gmail.com</a></footer>
</main>
<script>
(function () {{
  var q = document.getElementById('q'), count = document.getElementById('count'), empty = document.getElementById('empty');
  var secs = [].slice.call(document.querySelectorAll('.sec')), pills = [].slice.call(document.querySelectorAll('.pill'));
  var only = null;
  function run() {{
    var term = q.value.trim().toLowerCase(), shown = 0;
    secs.forEach(function (s) {{
      var rows = [].slice.call(s.querySelectorAll('tbody tr')), vis = 0;
      var inSec = only === null || String(only) === s.getAttribute('data-sec');
      rows.forEach(function (r) {{
        var ok = inSec && (!term || r.textContent.toLowerCase().indexOf(term) !== -1);
        r.style.display = ok ? '' : 'none'; if (ok) vis++;
      }});
      s.style.display = vis ? '' : 'none'; shown += vis;
    }});
    count.textContent = shown + (shown === 1 ? ' source' : ' sources');
    empty.style.display = shown ? 'none' : 'block';
  }}
  q.addEventListener('input', run);
  pills.forEach(function (p) {{
    p.addEventListener('click', function () {{
      var id = p.getAttribute('data-sec'), on = p.getAttribute('aria-pressed') === 'true';
      pills.forEach(function (x) {{ x.setAttribute('aria-pressed', 'false'); }});
      only = on ? null : Number(id); if (!on) p.setAttribute('aria-pressed', 'true'); run();
    }});
  }});
}})();
</script>
</body>
</html>
"""


if __name__ == "__main__":
    out = HERE / "site" / "credits.html"
    out.write_text(page(), encoding="utf-8")
    print("wrote", out, out.stat().st_size, "bytes")
