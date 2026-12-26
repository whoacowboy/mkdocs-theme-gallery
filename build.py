#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml", "playwright"]
# ///
"""Build the MkDocs theme gallery.

Reads the Theming section of the MkDocs catalog, builds the sample site once
per theme into dist/<theme>/, screenshots each one, and writes dist/index.html.

Run with:  uv run build.py
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import functools
import html
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
SAMPLE_DOCS = ROOT / "sample" / "docs"
WORK = ROOT / ".work"
DIST = ROOT / "dist"
CATALOG_URL = "https://raw.githubusercontent.com/mkdocs/catalog/main/projects.yaml"
CATALOG_PAGE = "https://github.com/mkdocs/catalog#-theming"
PYTHON = "3.11"

# Many catalog themes are old. Each is tried against current MkDocs first and
# then against older releases, and the card says which one worked.
ATTEMPTS = [
    ("1.6", ["mkdocs>=1.6,<2"]),
    ("1.3", ["mkdocs==1.3.1", "jinja2<3.1"]),
    ("1.1", ["mkdocs==1.1.2", "jinja2<3.1", "markdown<3.4"]),
]

BASE_CONFIG = {
    "site_name": "Kestrel",
    "site_description": "Sample documentation for the MkDocs theme gallery",
    "site_author": "MkDocs theme gallery",
    "copyright": "Sample content, MIT licensed",
    "nav": [
        {"Home": "index.md"},
        {"Getting started": "getting-started.md"},
        {
            "Guide": [
                {"Configuration": "guide/configuration.md"},
                {"Typography sampler": "guide/elements.md"},
            ]
        },
        {
            "Reference": [
                {"Commands": "reference/cli.md"},
                {"Changelog": "reference/changelog.md"},
            ]
        },
        {"About": "about.md"},
    ],
    "markdown_extensions": [
        "admonition",
        "attr_list",
        "def_list",
        "footnotes",
        "tables",
        "fenced_code",
        {"toc": {"permalink": True}},
    ],
}


def load_themes() -> list[dict]:
    with urllib.request.urlopen(CATALOG_URL, timeout=60) as resp:
        catalog = yaml.safe_load(resp.read())
    extra = yaml.safe_load((ROOT / "extra.yaml").read_text())

    themes = [dict(t, builtin=True) for t in extra.get("builtin", [])]
    for project in catalog["projects"]:
        if project.get("category") != "theming":
            continue
        names = project.get("mkdocs_theme") or []
        if isinstance(names, str):
            names = [names]
        if project.get("github_id"):
            repo = f"https://github.com/{project['github_id']}"
        elif project.get("gitlab_id"):
            repo = f"https://gitlab.com/{project['gitlab_id']}"
        else:
            repo = None
        pypi = project.get("pypi_id")
        for name in names:
            themes.append(
                {
                    "theme": name,
                    "project": project["name"],
                    "install": pypi,
                    "pypi": f"https://pypi.org/project/{pypi}/" if pypi else None,
                    "repo": repo,
                }
            )

    overrides = extra.get("overrides") or {}
    for theme in themes:
        theme.update(overrides.get(theme["theme"], {}))
    return themes


def build_one(theme: dict) -> dict:
    name = theme["theme"]
    work = WORK / name
    out = DIST / name
    work.mkdir(parents=True, exist_ok=True)

    config = dict(BASE_CONFIG)
    config["theme"] = {"name": theme.get("theme_name", name), **theme.get("theme_options", {})}
    config.update(theme.get("config", {}))
    config["docs_dir"] = str(SAMPLE_DOCS)
    config["site_dir"] = str(out)
    config_path = work / "mkdocs.yml"
    config_path.write_text(yaml.safe_dump(config, sort_keys=False))

    result = dict(theme, status="failed", mkdocs=None, error=None)
    if not theme.get("builtin") and not theme.get("install"):
        result["error"] = "Not published on PyPI"
        return result

    extra_reqs = [r for r in [theme.get("install"), *theme.get("requirements", [])] if r]
    log = []
    for label, reqs in ATTEMPTS:
        shutil.rmtree(out, ignore_errors=True)
        cmd = ["uv", "run", "--no-project", "--python", PYTHON]
        for req in [*reqs, *extra_reqs]:
            cmd += ["--with", req]
        cmd += ["mkdocs", "build", "--quiet", "--config-file", str(config_path)]
        try:
            proc = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=900)
            output, code = proc.stdout + proc.stderr, proc.returncode
        except subprocess.TimeoutExpired:
            output, code = "timed out", 1
        log.append(f"=== mkdocs {label} (exit {code}) ===\n{output}")
        if code == 0 and (out / "index.html").is_file():
            result.update(status="ok", mkdocs=label)
            break
        lines = [ln for ln in output.strip().splitlines() if ln.strip()]
        result["error"] = lines[-1][:300] if lines else f"exit {code}"
    else:
        shutil.rmtree(out, ignore_errors=True)
    (work / "build.log").write_text("\n".join(log))
    if result["status"] == "ok":
        result["error"] = None
    return result


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):  # noqa: D102
        pass


def take_screenshots(results: list[dict]) -> None:
    install = [sys.executable, "-m", "playwright", "install", "chromium"]
    if os.environ.get("CI"):
        install.insert(4, "--with-deps")
    subprocess.run(install, check=True)

    from playwright.sync_api import sync_playwright

    thumbs = DIST / "thumbs"
    thumbs.mkdir(parents=True, exist_ok=True)
    handler = functools.partial(QuietHandler, directory=str(DIST))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        for r in results:
            if r["status"] != "ok":
                continue
            url = f"{base}/{r['theme']}/"
            try:
                try:
                    page.goto(url, wait_until="networkidle", timeout=20000)
                except Exception:
                    page.goto(url, wait_until="load", timeout=20000)
                page.wait_for_timeout(300)
                page.screenshot(path=str(thumbs / f"{r['theme']}.jpg"), type="jpeg", quality=78)
                r["thumb"] = f"thumbs/{r['theme']}.jpg"
            except Exception as exc:  # a missing thumbnail should not fail the build
                print(f"  screenshot failed for {r['theme']}: {exc}", flush=True)
        browser.close()
    server.shutdown()


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MkDocs theme gallery</title>
<meta name="description" content="Every theme in the MkDocs catalog, built from the same sample site.">
<style>
:root {
  --bg: #f4f2ee; --panel: #ffffff; --ink: #1d1f23; --muted: #666b74;
  --line: #dcd8d0; --accent: #1f5f8b; --bad: #a33a2b; --shadow: 0 1px 2px rgba(20,20,20,.06), 0 6px 20px rgba(20,20,20,.06);
}
@media (prefers-color-scheme: dark) {
  :root { --bg: #15171a; --panel: #1e2126; --ink: #e9e7e2; --muted: #9aa0a9;
          --line: #30343b; --accent: #7db8de; --bad: #e08a7c; --shadow: 0 1px 2px rgba(0,0,0,.4); }
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink);
       font: 16px/1.5 ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
a { color: var(--accent); }
header { max-width: 1400px; margin: 0 auto; padding: 3rem 1.5rem 1rem; }
h1 { font: 700 clamp(2rem, 4vw, 3rem)/1.1 ui-serif, Georgia, "Times New Roman", serif; margin: 0 0 .75rem; letter-spacing: -.01em; }
header p { max-width: 62ch; margin: 0 0 1.5rem; color: var(--muted); }
.bar { display: flex; flex-wrap: wrap; gap: .75rem 1.25rem; align-items: center; }
.bar input[type=search] { flex: 1 1 16rem; max-width: 26rem; padding: .6rem .8rem; font: inherit; color: inherit;
  background: var(--panel); border: 1px solid var(--line); border-radius: 8px; }
.bar label { color: var(--muted); font-size: .9rem; display: flex; gap: .4rem; align-items: center; }
#count { color: var(--muted); font-size: .9rem; margin-left: auto; font-variant-numeric: tabular-nums; }
main { max-width: 1400px; margin: 0 auto; padding: 1rem 1.5rem 3rem;
       display: grid; gap: 1.5rem; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); }
.card { background: var(--panel); border: 1px solid var(--line); border-radius: 12px; overflow: hidden;
        box-shadow: var(--shadow); display: flex; flex-direction: column; transition: transform .15s ease, border-color .15s ease; }
.card:hover { transform: translateY(-3px); border-color: var(--accent); }
.shot { display: block; aspect-ratio: 16 / 10; background: var(--bg); border-bottom: 1px solid var(--line); overflow: hidden; }
.shot img { width: 100%; height: 100%; object-fit: cover; object-position: top left; display: block; }
.shot.none { display: grid; place-items: center; color: var(--muted); font-size: .9rem; text-align: center; padding: 1rem; }
.meta { padding: .9rem 1rem 1rem; display: flex; flex-direction: column; gap: .35rem; flex: 1; }
.meta h2 { margin: 0; font: 600 1.05rem/1.3 ui-monospace, SFMono-Regular, Menlo, monospace; }
.meta h2 a { color: inherit; text-decoration: none; }
.meta h2 a:hover { color: var(--accent); }
.project { color: var(--muted); font-size: .9rem; }
.links { margin-top: auto; padding-top: .5rem; display: flex; flex-wrap: wrap; gap: .25rem 1rem; font-size: .85rem; align-items: baseline; }
.tag { margin-left: auto; color: var(--muted); font-size: .78rem; border: 1px solid var(--line); border-radius: 999px; padding: .05rem .55rem; white-space: nowrap; }
.failed .tag { color: var(--bad); border-color: currentColor; }
.error { color: var(--muted); font-size: .8rem; overflow-wrap: anywhere; }
footer { max-width: 1400px; margin: 0 auto; padding: 0 1.5rem 3rem; color: var(--muted); font-size: .85rem; }
[hidden] { display: none !important; }
</style>
</head>
<body>
<header>
  <h1>MkDocs theme gallery</h1>
  <p>Every theme in the <a href="__CATALOG__">MkDocs catalog</a>, plus the two built-in ones,
     rendering the same sample site. Pick a thumbnail to browse the full site in that theme.</p>
  <div class="bar">
    <input id="q" type="search" placeholder="Filter themes" aria-label="Filter themes" autocomplete="off">
    <label><input id="hide" type="checkbox"> Hide themes that did not build</label>
    <span id="count"></span>
  </div>
</header>
<main id="grid">
__CARDS__
</main>
<footer>__FOOTER__</footer>
<script>
const q = document.getElementById('q'), hide = document.getElementById('hide');
const cards = [...document.querySelectorAll('.card')], count = document.getElementById('count');
function apply() {
  const term = q.value.trim().toLowerCase();
  let shown = 0;
  for (const c of cards) {
    const off = (term && !c.dataset.search.includes(term)) || (hide.checked && c.classList.contains('failed'));
    c.hidden = off;
    if (!off) shown++;
  }
  count.textContent = shown + ' of ' + cards.length + ' themes';
}
q.addEventListener('input', apply); hide.addEventListener('change', apply); apply();
</script>
</body>
</html>
"""


def render_card(r: dict) -> str:
    e = html.escape
    name = r["theme"]
    ok = r["status"] == "ok"
    links = []
    if ok:
        links.append(f'<a href="{e(name)}/">Live preview</a>')
    if r.get("repo"):
        links.append(f'<a href="{e(r["repo"])}">Source</a>')
    if r.get("pypi"):
        links.append(f'<a href="{e(r["pypi"])}">PyPI</a>')
    if ok:
        tag = f'<span class="tag">MkDocs {e(r["mkdocs"])}</span>'
        if r.get("thumb"):
            shot = (
                f'<a class="shot" href="{e(name)}/"><img loading="lazy" width="1280" height="800" '
                f'src="{e(r["thumb"])}" alt="Screenshot of the {e(name)} theme"></a>'
            )
        else:
            shot = f'<a class="shot none" href="{e(name)}/">No screenshot</a>'
        title = f'<a href="{e(name)}/">{e(name)}</a>'
        error = ""
    else:
        tag = '<span class="tag">did not build</span>'
        shot = '<div class="shot none">Did not build</div>'
        title = e(name)
        error = f'<div class="error">{e(r.get("error") or "")}</div>'
    search = e(f'{name} {r["project"]}'.lower())
    return (
        f'<article class="card{"" if ok else " failed"}" data-search="{search}">{shot}'
        f'<div class="meta"><h2>{title}</h2><div class="project">{e(r["project"])}</div>{error}'
        f'<div class="links">{" ".join(links)}{tag}</div></div></article>'
    )


def write_index(results: list[dict]) -> None:
    ok = sum(r["status"] == "ok" for r in results)
    today = dt.date.today().isoformat()
    footer = (
        f"{ok} of {len(results)} themes built on {today}. "
        f'Theme list from the <a href="{CATALOG_PAGE}">MkDocs catalog</a>. '
        "Each theme belongs to its authors; the sample content is MIT licensed."
    )
    page = (
        PAGE.replace("__CATALOG__", CATALOG_PAGE)
        .replace("__CARDS__", "\n".join(render_card(r) for r in results))
        .replace("__FOOTER__", footer)
    )
    (DIST / "index.html").write_text(page)
    (DIST / ".nojekyll").write_text("")
    (DIST / "results.json").write_text(json.dumps(results, indent=2))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", help="comma-separated theme names to build (for debugging)")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--skip-screenshots", action="store_true")
    args = parser.parse_args()

    themes = load_themes()
    if args.only:
        wanted = set(args.only.split(","))
        themes = [t for t in themes if t["theme"] in wanted]
    print(f"Building {len(themes)} themes", flush=True)

    shutil.rmtree(DIST, ignore_errors=True)
    DIST.mkdir(parents=True)
    with cf.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = {pool.submit(build_one, t): t["theme"] for t in themes}
        done = {}
        for fut in cf.as_completed(futures):
            r = fut.result()
            done[r["theme"]] = r
            note = f"mkdocs {r['mkdocs']}" if r["status"] == "ok" else r["error"]
            print(f"  {r['status']:6} {r['theme']:30} {note}", flush=True)
    results = [done[t["theme"]] for t in themes]

    if not args.skip_screenshots:
        take_screenshots(results)
    write_index(results)

    ok = sum(r["status"] == "ok" for r in results)
    print(f"{ok} of {len(results)} themes built. Output in {DIST}", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
