title: Overview
description: Guides, reference and connectors for Elver, and a first pipeline file to start from.
kind: docs
---
<h1 class="pick"><label class="f">Load from <select id="from"><option value="csv">CSV files</option><option value="duckdb">DuckDB</option><option value="json">JSON files</option><option value="postgres" selected>Postgres</option><option value="sqlite">SQLite</option></select></label> <label class="t">to <select id="to"><option value="csv">CSV files</option><option value="duckdb" selected>DuckDB</option><option value="json">JSON files</option><option value="postgres">Postgres</option><option value="sqlite">SQLite</option></select></label>, <label><select id="much" aria-label="How much to load"><option value="all">everything each time</option><option value="new">only what is new</option></select></label></h1>
<div class="result">
<figure class="code"><figcaption>orders.yaml</figcaption><pre tabindex="0"><code id="file"><span class="a">from</span>: { <span class="k">postgres</span>: { url: "<span class="v">${PG_URL}</span>" } }
<span class="b">to</span>:   { <span class="k">duckdb</span>: { path: warehouse.duckdb } }
<span class="k">streams</span>: [orders, customers]</code></pre></figure>
<div class="term"><p class="cmd">elver check orders.yaml</p><p class="cmd">elver plan orders.yaml</p><p class="cmd">elver run orders.yaml</p></div>
</div>
<p class="hint" id="hint" aria-live="polite">Every run loads both tables in full and replaces the old copy in one step.</p>
{{shelf}}
<script src="../assets/picker.js" defer></script>
