# MkDocs theme gallery

One page of thumbnails for every theme in the
[MkDocs catalog](https://github.com/mkdocs/catalog#-theming), plus the two
themes built into MkDocs. Each thumbnail links to a complete sample site built
with that theme, so themes can be compared on identical content.

## How it works

`build.py` does everything:

1. Downloads the catalog's `projects.yaml` and takes every theme name from the
   Theming category. `extra.yaml` adds the built-in themes and holds per-theme
   fixes (renamed themes, themes that need options, themes not on PyPI).
2. Builds `sample/docs` once per theme into `dist/<theme>/`. Each theme is
   installed into its own throwaway environment with `uv`. Current MkDocs is
   tried first, then two older releases for themes that no longer work.
3. Screenshots each built home page with headless Chromium into `dist/thumbs/`.
4. Writes `dist/index.html`, the gallery page. Themes that fail to build keep
   a card that says so.

## Run it locally

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv run build.py
python3 -m http.server -d dist 8000
```

Useful flags: `--only material,cinder` builds a subset, `--skip-screenshots`
skips the browser step, `--jobs N` sets how many themes build at once. Build
logs for each theme are in `.work/<theme>/build.log`.

## Publishing

The workflow in `.github/workflows/pages.yml` runs the build and deploys
`dist/` to GitHub Pages on every push to `main` and once a week.

## License

The build script and sample content are MIT licensed. Each theme belongs to
its authors and keeps its own license.
