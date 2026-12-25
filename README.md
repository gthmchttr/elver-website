# Elver website

The landing page and documentation of [Elver](https://github.com/gthmchttr/elver), at https://gthmchttr.github.io/elver-website/.

```sh
python3 build.py    # writes dist/, open dist/index.html
```

Pages are in `content/`. The pipelines that the docs offer are in `scenarios.py`, and the examples of the settings in `content/settings/`. `record.py` runs all of them and records what Elver prints, what each type becomes (`record_types.py`) and what common failures look like (`record_failures.py`). `content/speed.json` holds the measurements of the page about speed.

A part of a page can depend on what the reader chose: `## Title {when: from=postgres scenario=follow}` for a section, and a line `@when to=files` before a paragraph, list or code block.
A push to `main` builds the site and puts it on the `gh-pages` branch, which GitHub Pages serves.

Text and code are under [MIT](LICENSE-MIT) or [Apache 2.0](LICENSE-APACHE), as you prefer. The font Recursive is under the SIL Open Font License.
