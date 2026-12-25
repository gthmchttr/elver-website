const FROM = { csv: '{ path: "data/*.csv" }', json: '{ path: "data/*.json" }', postgres: '{ url: "${PG_URL}" }', sqlite: "{ path: shop.db }", duckdb: "{ path: shop.duckdb }" };
const TO = { csv: "{ path: out }", json: "{ path: out }", postgres: '{ url: "${PG_URL}" }', sqlite: "{ path: copy.db }", duckdb: "{ path: warehouse.duckdb }" };
const [f, t, m] = ["from", "to", "much"].map((id) => document.getElementById(id));
const isFile = (name) => name === "csv" || name === "json";
const key = (name) => `<span class="k">${name}</span>`;
const value = (text) => text.replace(/\$\{\w+\}/g, '<span class="v">$&</span>');

function show() {
  const from = f.value, to = t.value, some = m.value === "new";
  const cursor = from === "sqlite" || from === "duckdb";
  const append = isFile(from) || isFile(to);
  const target = from === "postgres" && to === "postgres" ? '{ url: "${TARGET_URL}" }' : TO[to];
  let more = "", hint;
  if (some) {
    more = `\n${key("defaults")}:\n  ${key("read")}: ${cursor ? `{ ${key("cursor")}: updated_at }` : "resume"}\n  ${key("write")}: ${append ? "append" : "merge"}`;
    if (from === "duckdb" && !append) more += `\n  ${key("key")}: id`;
  }
  if (!some) hint = "Every run loads both tables in full and replaces the old copy in one step.";
  else if (isFile(from)) hint = "Each run loads the files that are new since the last one. Put new rows in new files.";
  else if (from === "postgres") hint = `Each run loads what changed since the last one${append ? ", as added rows." : ", including deleted rows."} Postgres needs <code>wal_level=logical</code>, and each table a primary key.`;
  else hint = `Each run loads the rows with a higher <code>updated_at</code>. Deleted rows are not noticed.${append ? " The newest rows wait until later ones arrive, so that none is loaded twice." : ""}`;
  document.getElementById("file").innerHTML = `<span class="a">from</span>: { ${key(from)}: ${value(FROM[from])} }\n<span class="b">to</span>:   { ${key(to)}: ${value(target)} }\n${key("streams")}: [orders, customers]${more}`;
  document.getElementById("hint").innerHTML = hint;
}
for (const select of [f, t, m]) select.addEventListener("change", show);
show();
