# Elver website

The landing page and documentation of [Elver](https://github.com/gthmchttr/elver), at https://gthmchttr.github.io/elver-website/.

```sh
python3 build.py    # writes dist/, open dist/index.html
```

Generic pages and one page for each connector are in `content/docs/`. The page of a source and a destination, such as `postgres-to-duckdb.html`, is `content/pair.md`, filled in for each of the 256 pairs. Its guide is `content/scenarios.md`, and its pipelines are in `scenarios.py`. In both files, a line `@when from=postgres to=files` before a paragraph, list or code block keeps it to those pairs.

The settings of the connectors, with what they accept and their examples, are in `content/settings/`. Those of the pipeline are in `content/docs/pipeline-file.md`. `content/recommended.md` holds the settings that a source and destination are shown with. `record.py` runs all pipelines and examples and records what Elver prints, what each type becomes (`record_types.py`) what common failures look like (`record_failures.py`), and the outputs of the general pages (`record_output.py`). `content/speed.json` holds the measurements of reading and writing.

A push to `main` builds the site and puts it on the `gh-pages` branch, which GitHub Pages serves.

Text and code are under [MIT](LICENSE-MIT) or [Apache 2.0](LICENSE-APACHE), as you prefer. The font Recursive is under the SIL Open Font License.
