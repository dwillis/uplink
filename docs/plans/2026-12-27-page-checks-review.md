# Page-Check Review Tool Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build `src/review_page_checks.py` — a localhost browser tool for reviewing the 44 HELD edits in `work/page_checks/` next to their cited scan pages, recording Accept/Reject/Skip verdicts, and printing the `check_pages.py --apply ... --include-held` command to run.

**Architecture:** Single-file stdlib Python script with two modes: `--serve` runs an `http.server` app (scan PNG left via on-demand pypdfium2 render, edit + word-level diff right, verdicts POSTed to `work/review/decisions.jsonl`); `--finish` prunes rejected edits from the check JSONs and prints the apply command. The tool never writes to `issues/` — corpus mutation stays with `check_pages.py --apply --include-held`, run by the user.

**Tech Stack:** Python 3.12 stdlib (`http.server`, `json`, `difflib`, `urllib.parse`), plus in-repo modules `check_pages` (`review_edits`, `load_issue`, `page_count`, `write_summary`, `CHECKS_DIR`, `DPI`, `RENDER_LOCK`), `fidelity.IssueSource`, `pipeline_common` paths, `extract_pdf_pages.render_page_png` (pypdfium2). No new dependencies. Embedded HTML/CSS/JS, no build step.

**Repo cautions (read first):**
- This is the `truncation-audit` branch with **uncommitted modifications to `issues/*.json`** from other work. Every commit in this plan must add ONLY the files it names — never `git add -A`, never touch `issues/`.
- `work/` is gitignored, and `work/page_checks/*.json` are NOT tracked — pruning them in `--finish` has no git safety net, hence the backup step built into `--finish`.
- The repo has no test suite by design. TDD here means: small verifiable steps with exact commands and expected outputs (failing first where applicable), doctests for the one non-trivial pure function, and manual verification of the server/UI via curl and the browser.
- Design doc: `docs/plans/2026-12-27-page-checks-review-design.md` (committed).

**Key facts from `src/check_pages.py` that the code depends on:**
- `review_edits(text, edits, source, include_held=False)` → `(accepted, [(edit, why_held)])`; already-applied edits are silently dropped.
- Edits are dicts `{"page", "find", "replace", "reason"}`; `page` is a 1-based scan number into `pdfs/{stem}.pdf`.
- Check articles are matched to issue articles by `r["id"]` (see `apply_check`), not by position.
- `--include-held` applies **all** of an article's outstanding held edits, so a mixed accept/skip verdict on one article cannot be expressed as a command — `--finish` must warn about those.
- `IssueSource(stem)` comes from `fidelity.py` and loads `text/{stem}.txt`.
- `render_page_png(pdf_path, page_num, output_path, dpi=...)` writes a PNG file; check_pages uses `DPI = 150`.

---

### Task 1: Script scaffold + queue builder + `--list`

A `--list` mode prints the held-edit queue as JSON. It is the debug view for the
queue builder and the harness that verifies Task 1.

**Files:**
- Create: `src/review_page_checks.py`

**Step 1: Write the scaffold with a stub `build_queue`**

```python
#!/usr/bin/env python3
"""
Review held page-check edits in a browser, next to the cited scan pages.

check_pages.py holds back edits it doesn't dare make alone (big removals,
added wording the OCR doesn't support). --serve shows each held edit beside
the scan page it cites and records accept/reject/skip verdicts to
work/review/decisions.jsonl; --finish prunes rejected edits from the check
files and prints the check_pages.py command that makes the accepted ones.

Usage:
    uv run python src/review_page_checks.py --list           # the queue, as JSON
    uv run python src/review_page_checks.py --serve          # review in browser
    uv run python src/review_page_checks.py --finish         # prune rejects, print command
"""

import argparse
import json
import os
import re
import sys
import time
from collections import defaultdict

sys.path.insert(0, os.path.dirname(__file__))
from check_pages import (  # noqa: E402
    CHECKS_DIR, DPI, PDF_DIR, RENDER_LOCK, load_issue, page_count, review_edits, write_summary)
from fidelity import IssueSource  # noqa: E402
from pipeline_common import WORK_DIR  # noqa: E402

REVIEW_DIR = WORK_DIR / "review"
CACHE_DIR = REVIEW_DIR / "cache"
DECISIONS_PATH = REVIEW_DIR / "decisions.jsonl"


def build_queue():
    raise NotImplementedError


def main():
    ap = argparse.ArgumentParser(description="Review held page-check edits against their scans")
    ap.add_argument("--list", action="store_true", help="Print the held-edit queue as JSON")
    ap.add_argument("--serve", action="store_true", help="Run the browser review on localhost")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--finish", action="store_true",
                    help="Prune rejected edits and print the apply command")
    args = ap.parse_args()
    if args.list:
        queue, unreviewable = build_queue()
        print(json.dumps({"total": len(queue), "unreviewable": unreviewable, "items": queue},
                         indent=2, ensure_ascii=False))
        return
    ap.error("pass --list, --serve or --finish")


if __name__ == "__main__":
    main()
```

**Step 2: Run `--list` to verify it fails**

Run: `uv run python src/review_page_checks.py --list`
Expected: FAIL — `NotImplementedError` traceback.

**Step 3: Implement `build_queue`**

Replace the stub (above `main`):

```python
def build_queue():
    """Every edit review_edits() still holds, across all saved checks.

    Items carry everything the review page shows; unreviewable entries name a
    check file that couldn't be loaded, for the finish view.
    """
    queue, unreviewable = [], []
    for path in sorted(CHECKS_DIR.glob("*.json")):
        try:
            check = json.loads(path.read_text())
            issue = load_issue(check["stem"])
            source = IssueSource(check["stem"])
            pdf = PDF_DIR / f"{check['stem']}.pdf"
            pages_total = page_count(check["stem"]) if pdf.exists() else 0
        except Exception as e:
            unreviewable.append({"stem": path.stem, "why": f"couldn't load: {e}"})
            continue
        by_id = {a["id"]: i for i, a in enumerate(issue["articles"])}
        for r in check["articles"]:
            i = by_id.get(r["id"])
            if i is None:
                unreviewable.append(
                    {"stem": check["stem"], "article": r["index"],
                     "why": f"article id {r.get('id')!r} not in the issue"})
                continue
            _, held = review_edits(issue["articles"][i]["full_text"], r["edits"], source)
            for e, why in held:
                queue.append({
                    "stem": check["stem"], "index": r["index"], "id": r["id"],
                    "headline": r["headline"], "page": e["page"],
                    "find": e["find"], "replace": e["replace"],
                    "reason": e["reason"], "held": why,
                    "note": r.get("unreadable_or_missing", ""),
                    "page_count": pages_total,
                })
    return queue, unreviewable
```

(Identity note: an edit is identified by `(stem, article index in the check, find)`.
`index` is the check's own article index field, which is what `check_pages.py`
apply targets use — `<stem>:<index>`.)

**Step 4: Run `--list` and verify against the report**

Run: `uv run python src/review_page_checks.py --list | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['total'], 'held;', len(d['unreviewable']), 'unreviewable')"`
Expected: `44 held; 0 unreviewable` (the same count as `grep -c HELD reports/page_checks.md`; if `issues/` changed since the report was written, a small difference is fine — eyeball the diff if so).

**Step 5: Commit**

```bash
git add src/review_page_checks.py
git commit -m "Add page-check review scaffold with held-edit queue builder"
```

---

### Task 2: Word-level diff helper (doctests, failing first)

The front end needs the find/replace pair aligned word-by-word. Compute it in
Python with `difflib` so the JS stays dumb; the API sends ops the page renders.
This is the one non-trivial pure function — it gets doctests (run with
`python -m doctest`, no framework).

**Files:**
- Modify: `src/review_page_checks.py`

**Step 1: Write the docstring + stub (doctests must fail)**

Add above `build_queue`:

```python
def word_diff(old, new):
    """Align two strings word for word as (tag, text) runs.

    Tags: "eq" (in both), "del" (only in old), "ins" (only in new).
    Whitespace stays attached to its word so runs concatenate losslessly.

    >>> word_diff("a b c", "a x c")
    [('eq', 'a '), ('del', 'b '), ('ins', 'x '), ('eq', 'c')]
    >>> word_diff("", "new words")
    [('ins', 'new words')]
    >>> word_diff("gone.", "")
    [('del', 'gone.')]
    >>> "".join(t for _, t in word_diff("one two  three", "one three"))
    'one two  three'
    """
    return []
```

Run: `uv run python -m doctest src/review_page_checks.py`
Expected: FAIL — 4 failures, each showing `Got: []`.

**Step 2: Implement with `difflib.SequenceMatcher`**

Replace the `return []` body:

```python
    import difflib
    old_t, new_t = re.findall(r"\S+\s*", old), re.findall(r"\S+\s*", new)
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old_t, new_t).get_opcodes():
        if tag == "equal":
            out.append(("eq", "".join(old_t[i1:i2])))
        elif tag == "delete":
            out.append(("del", "".join(old_t[i1:i2])))
        elif tag == "insert":
            out.append(("ins", "".join(new_t[j1:j2])))
        else:  # replace = a del followed by an ins
            out.append(("del", "".join(old_t[i1:i2])))
            out.append(("ins", "".join(new_t[j1:j2])))
    return out
```

Run: `uv run python -m doctest src/review_page_checks.py`
Expected: PASS (no output; doctests are silent on success).

**Step 3: Attach the diff to queue items**

In `build_queue`'s `queue.append({...})` dict, add one line after `"held": why,`:

```python
                    "diff": word_diff(e["find"], e["replace"]),
```

Run: `uv run python src/review_page_checks.py --list | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['items'][0]['diff'][:3])"`
Expected: a list of `[tag, text]` pairs, e.g. `[['eq', '...'], ['ins', '...'], ['eq', '...']]`.

**Step 4: Commit**

```bash
git add src/review_page_checks.py
git commit -m "Add word-level diff helper for review display"
```

---

### Task 3: HTTP server — `/`, `/api/queue`, `/page`

The server holds the queue in memory, filters out decided edits, renders scan
pages on demand into a disk cache, and records verdicts. Front-end page comes
in Task 4; this task is verified with curl.

**Files:**
- Modify: `src/review_page_checks.py`

**Step 1: Add imports and server code**

Add to the stdlib imports near the top (`import time` is already there):

```python
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit
```

Add below `build_queue` (before `main`):

```python
STEM_RE = re.compile(r"\d{4}_\d{2}")

# Each verdict is one JSON line: stem/index/find + verdict + local timestamp.
def record_decision(d):
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    d = {**d, "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    with DECISIONS_PATH.open("a") as f:
        f.write(json.dumps(d, ensure_ascii=False) + "\n")
    return d


def load_decisions():
    """Latest verdict per (stem, index, find); malformed lines skipped."""
    latest, bad = {}, 0
    if DECISIONS_PATH.exists():
        for line in DECISIONS_PATH.read_text().splitlines():
            if not line.strip():
                continue
            try:
                d = json.loads(line)
                latest[d["stem"], d["index"], d["find"]] = d["verdict"]
            except (json.JSONDecodeError, KeyError):
                bad += 1
    if bad:
        print(f"warning: skipped {bad} malformed line(s) in {DECISIONS_PATH}", file=sys.stderr)
    return latest


def undo_last():
    """Drop the most recent decision line (the file is append-only)."""
    if not DECISIONS_PATH.exists():
        return
    lines = [l for l in DECISIONS_PATH.read_text().splitlines(keepends=True) if l.strip()]
    if lines:
        DECISIONS_PATH.write_text("".join(lines[:-1]))


def page_png(stem, n):
    if not STEM_RE.fullmatch(stem):
        raise ValueError("bad stem")
    cache = CACHE_DIR / f"{stem}_{n:02}_{DPI}.png"
    if not cache.exists():
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        with RENDER_LOCK:  # PDFium is not thread-safe (check_pages.py has the same rule)
            render_page_png(PDF_DIR / f"{stem}.pdf", n, cache, dpi=DPI)
    return cache
```

Also add `render_page_png` to the imports at the top of the file:

```python
from extract_pdf_pages import render_page_png  # noqa: E402
```

**Step 2: Add the request handler and `serve()`**

Add below `page_png`:

```python
class ReviewHandler(BaseHTTPRequestHandler):
    def _send(self, body, content_type="application/json", status=200):
        data = body if isinstance(body, bytes) else body.encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path, _, query = urlsplit(self.path)
        q = parse_qs(query)
        if path == "/":
            self._send(PAGE, "text/html; charset=utf-8")
        elif path == "/api/queue":
            items = [it for it in self.server.queue
                     if (it["stem"], it["index"], it["find"]) not in self.server.decided]
            self._send(json.dumps({
                "total": len(self.server.queue),
                "remaining": len(items),
                "unreviewable": self.server.unreviewable,
                "items": items,
            }, ensure_ascii=False))
        elif path == "/page":
            try:
                stem, n = q["stem"][0], int(q["page"][0])
                if not 1 <= n <= self.server.queue_pages.get(stem, 0):
                    raise ValueError("unknown page")
                self._send(page_png(stem, n).read_bytes(), "image/png")
            except (KeyError, ValueError, FileNotFoundError):
                self._send(b"not found", "text/plain", 404)
        else:
            self._send(b"not found", "text/plain", 404)

    def do_POST(self):
        path = urlsplit(self.path).path
        try:
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        except (json.JSONDecodeError, TypeError, ValueError):
            self._send(b"bad request", "text/plain", 400)
            return
        if path == "/api/decision":
            d = {k: body[k] for k in ("stem", "index", "find", "verdict")}
            if d["verdict"] not in ("accept", "reject", "skip"):
                self._send(b"bad verdict", "text/plain", 400)
                return
            record_decision(d)
            self.server.decided.add((d["stem"], d["index"], d["find"]))
            self._send(json.dumps({"ok": True}))
        elif path == "/api/undo":
            undo_last()
            self.server.decided = set(load_decisions())
            self._send(json.dumps({"ok": True}))
        else:
            self._send(b"not found", "text/plain", 404)

    def log_message(self, fmt, *args):
        pass  # keep the terminal for finish output


PAGE = """<!doctype html><title>pending</title>placeholder"""


def serve(port):
    queue, unreviewable = build_queue()
    server = ThreadingHTTPServer(("127.0.0.1", port), ReviewHandler)
    server.queue, server.unreviewable = queue, unreviewable
    server.decided = set(load_decisions())
    server.queue_pages = {}
    stems = sorted({it["stem"] for it in queue})
    for stem in stems:
        try:
            server.queue_pages[stem] = page_count(stem)
        except Exception as e:
            print(f"warning: {stem}: can't count PDF pages ({e}); scans unavailable",
                  file=sys.stderr)
    print(f"{len(queue)} held edit(s), {len(server.decided)} already decided")
    print(f"Review at http://127.0.0.1:{port}  (Ctrl-C to stop)")
    server.serve_forever()
```

**Step 3: Wire `--serve` into `main`**

In `main()`, after the `args.list` block and before `ap.error(...)`:

```python
    if args.serve:
        serve(args.port)
        return
```

**Step 4: Verify with curl**

Run: `uv run python src/review_page_checks.py --serve --port 8642 &` (then run the curls, then `kill %1`)

```bash
sleep 1
curl -s http://127.0.0.1:8642/api/queue | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['total'], d['remaining'])"
curl -s -o /tmp/scan.png -w "%{http_code} %{size_download}\n" "http://127.0.0.1:8642/page?stem=1991_03&page=3"
curl -s -o /dev/null -w "%{http_code}\n" "http://127.0.0.1:8642/page?stem=1991_03&page=99"
curl -s -X POST -H "Content-Type: application/json" -d '{"stem":"1991_03","index":1,"find":"TESTONLY","verdict":"skip"}' http://127.0.0.1:8642/api/decision
curl -s -X POST http://127.0.0.1:8642/api/undo
cat work/review/decisions.jsonl || echo "(empty after undo)"
```

Expected:
- `44 44` (or matching current report count) on the first line — total and remaining equal before any decisions.
- `200` and a five-or-more-digit size for the PNG; visually check `/tmp/scan.png` is issue 1991_03 page 3.
- `404` for page 99.
- After the POST and undo: decisions file exists but the TESTONLY line is gone (`cat` shows nothing before undo... order as written shows the line then removes it — verify by running `cat` between the POST and undo too).
- The placeholder page: `curl -s http://127.0.0.1:8642/` → `<!doctype html><title>pending</title>placeholder`.

**Step 5: Commit**

```bash
git add src/review_page_checks.py
git commit -m "Add localhost review server with queue, scan and decision routes"
```

---

### Task 4: The review page (embedded HTML/JS)

Split view: scan left (zoom, page nudge), edit right (held badge, diff panes,
note), verdict buttons + keyboard, progress, undo. All DOM built with
`textContent` — corpus text contains literal HTML-ish tags, so `innerHTML`
with corpus content is out.

**Files:**
- Modify: `src/review_page_checks.py` (the `PAGE` constant only)

**Step 1: Replace the placeholder `PAGE`**

```python
PAGE = """<!doctype html>
<meta charset="utf-8">
<title>Uplink page-check review</title>
<style>
  :root { --del:#f8d7da; --ins:#d4edda; --ink:#212529; --line:#ccc; }
  * { box-sizing: border-box; }
  body { margin:0; font:14px/1.45 -apple-system, sans-serif; color:var(--ink); }
  header { position:sticky; top:0; background:#fff; border-bottom:1px solid var(--line);
           padding:.4rem .8rem; display:flex; gap:1rem; align-items:center; }
  header .title { font-weight:600; }
  header .grow { flex:1; }
  button { font:inherit; padding:.25rem .7rem; cursor:pointer; }
  .accept { background:var(--ins); } .reject { background:var(--del); }
  main { display:flex; height:calc(100vh - 45px); }
  #scan { flex:1; overflow:auto; background:#555; text-align:center; }
  #scan img { margin:10px auto; display:block; width:60%; background:#fff; }
  #edit { flex:1; overflow:auto; padding:.8rem 1rem; }
  .badge { display:inline-block; padding:.1rem .5rem; border-radius:.7rem;
           background:#fff3cd; font-size:12px; margin-left:.5rem; }
  .note { background:#e2e3e5; padding:.5rem .7rem; border-radius:.3rem; margin:.6rem 0; }
  pre { white-space:pre-wrap; font:13px/1.5 ui-monospace, monospace;
        border:1px solid var(--line); border-radius:.3rem; padding:.6rem .8rem; overflow-wrap:anywhere; }
  del { background:var(--del); text-decoration:line-through; }
  ins { background:var(--ins); text-decoration:none; }
  #done { font-size:20px; margin:2rem; }
</style>
<header>
  <span class="title" id="headline"></span>
  <button id="prevE">&#8592;</button><button id="nextE">&#8594;</button>
  <span id="progress"></span>
  <span class="grow"></span>
  <button id="zoomOut">&#8722;</button><button id="zoomIn">+</button>
  <button id="prevP">&#9664; page</button><span id="pageNo"></span><button id="nextP">page &#9654;</button>
  <button id="undo">Undo (u)</button>
</header>
<main>
  <div id="scan"><img id="img" alt="scan"></div>
  <div id="edit">
    <div>held: <span class="badge" id="held"></span> &nbsp; reason: <b id="reason"></b></div>
    <div class="note" id="note" hidden></div>
    <h4>stored (find)</h4><pre id="find"></pre>
    <h4>print (replace)</h4><pre id="replace"></pre>
    <p>
      <button class="accept" id="accept">Accept (a)</button>
      <button class="reject" id="reject">Reject (r)</button>
      <button id="skip">Skip (s)</button>
    </p>
    <div id="done" hidden></div>
  </div>
</main>
<script>
let items = [], i = 0, total = 0, remaining = 0, zoom = 60;
const $ = id => document.getElementById(id);

async function load() {
  const d = await (await fetch("/api/queue")).json();
  items = d.items; total = d.total; remaining = d.remaining; i = 0;
  show();
}
function span(tag, text) {
  if (tag === "eq") return document.createTextNode(text);
  const el = document.createElement(tag === "del" ? "del" : "ins");
  el.textContent = text; return el;
}
function show() {
  if (i >= items.length) {
    mainOff();
    $("done").hidden = false;
    $("done").textContent = remaining === 0
      ? "All " + total + " edits decided. Run: uv run python src/review_page_checks.py --finish"
      : (total - remaining) + " of " + total + " decided; rest skipped or undecided.";
    return;
  }
  const it = items[i], pn = parseInt(it.page) || 1;
  $("headline").textContent = it.stem + " [" + it.index + "] " + it.headline;
  $("held").textContent = it.held;
  $("reason").textContent = it.reason + "  (scan " + it.page + ")";
  const note = $("note"); note.hidden = !it.note;
  if (it.note) note.textContent = "Not recoverable: " + it.note;
  const f = $("find"), r = $("replace"); f.textContent = ""; r.textContent = "";
  for (const [tag, text] of it.diff) {
    if (tag !== "ins") f.appendChild(span(tag, text));
    if (tag !== "del") r.appendChild(span(tag, text));
  }
  $("progress").textContent = (total - remaining + " / " + total + " decided");
  setPage(pn);
}
let page = 1, pageCount = 1;
function setPage(n) {
  pageCount = items[i] ? Math.max(items[i].page_count, 1) : 1;
  page = Math.min(Math.max(n, 1), pageCount);
  $("pageNo").textContent = " " + page + "/" + pageCount + " ";
  $("img").src = "/page?stem=" + items[i].stem + "&page=" + page;
  $("img").style.width = zoom + "%";
}
function setZoom(z) { zoom = Math.min(Math.max(z, 20), 300); if (items[i]) setPage(page); }
function mainOff() { for (const id of ["find","replace","held","reason"]) $(id).textContent = ""; $("note").hidden = true; }
async function verdict(v) {
  const it = items[i];
  await fetch("/api/decision", {method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({stem: it.stem, index: it.index, find: it.find, verdict: v})});
  total++;  // progress counts decided; total stays, remaining drops
  total--;
  remaining--; items.splice(i, 1);
  if (i >= items.length) i = items.length - 1;
  if (i < 0) i = 0;
  show();
}
async function undo() {
  await fetch("/api/undo", {method: "POST"});
  await load();
}
$("accept").onclick = () => verdict("accept");
$("reject").onclick = () => verdict("reject");
$("skip").onclick = () => verdict("skip");
$("undo").onclick = undo;
$("prevE").onclick = () => { if (i > 0) i--; show(); };
$("nextE").onclick = () => { if (i < items.length - 1) i++; show(); };
$("prevP").onclick = () => setPage(page - 1);
$("nextP").onclick = () => setPage(page + 1);
$("zoomIn").onclick = () => setZoom(zoom + 15);
$("zoomOut").onclick = () => setZoom(zoom - 15);
document.addEventListener("keydown", e => {
  if (e.target.tagName === "INPUT" || e.metaKey || e.ctrlKey) return;
  const k = e.key.toLowerCase();
  if (k === "a") verdict("accept");
  else if (k === "r") verdict("reject");
  else if (k === "s") verdict("skip");
  else if (k === "u") undo();
  else if (k === "arrowleft") $("prevE").click();
  else if (k === "arrowright") $("nextE").click();
});
load();
</script>"""
```

(The `total++; total--;` lines are a no-op artifact to keep the progress math
obvious: decided count = total − remaining. Simplify to nothing if preferred,
but don't change the math: `total` is fixed at load, `remaining` drops per verdict.
Note `undo()` reloads the queue from the server, which is correct by
construction and cheap at 44 items.)

Run: `uv run python -c "import ast; src=open('src/review_page_checks.py').read(); ast.parse(src); print('syntax ok')"`
Expected: `syntax ok`.

**Step 2: Manual browser verification**

Run: `uv run python src/review_page_checks.py --serve`
Open http://127.0.0.1:8000 and verify, across at least these real items:
1. First item shows a scan whose visible text matches the `print` pane wording.
2. Press `a`: the item leaves the queue, progress increments; restart the server (`Ctrl-C`, same command) and confirm the decided item does NOT reappear (persistence works).
3. Press `u`: the item reappears.
4. Page ◀ ▶ buttons move between scans; zoom +/− resizes.
5. An item with a punch-hole note (e.g. 1992_04 MO Education) shows the grey "Not recoverable" box.
6. Corpus text with `<`/`>` characters renders as text, not markup (search an edit whose find contains a tag, if any; otherwise skip).
Remove the test verdict: `uv run python -c "import itertools; p='work/review/decisions.jsonl'; lines=open(p).readlines(); open(p,'w').writelines(lines[:-1])"` if you made any real ones during checking (or just `u` them).

**Step 3: Commit**

```bash
git add src/review_page_checks.py
git commit -m "Add browser review page with diff panes, verdicts and undo"
```

---

### Task 5: `--finish` — prune rejects, print the apply command

Processes `work/review/decisions.jsonl`: rejected edits are removed from their
check JSONs (with backups first — these files are untracked), accepted targets
become one printed command, mixed-verdict articles get a warning because
`--include-held` applies all of an article's held edits at once. Then the
report is rebuilt and the decisions file archived.

**Files:**
- Modify: `src/review_page_checks.py`

**Step 1: Write `finish()` and import `apply` pieces**

Add below `serve`:

```python
def finish():
    latest = load_decisions()
    if not latest:
        print(f"no decisions yet (nothing read from {DECISIONS_PATH})")
        return
    by_stem = defaultdict(dict)  # stem -> {find: (index, verdict)}
    for (stem, index, find), verdict in latest.items():
        by_stem[stem][find] = (index, verdict)

    accepted, rejected, skipped = defaultdict(set), 0, 0
    mixed = []
    for stem, decisions in sorted(by_stem.items()):
        path = CHECKS_DIR / f"{stem}.json"
        check = json.loads(path.read_text())
        changed = False
        per_index = defaultdict(set)
        for r in check["articles"]:
            kept = []
            for e in r["edits"]:
                verdict = latest.get((stem, r["index"], e["find"]))
                per_index[r["index"]].add(verdict)
                if verdict == "reject":
                    rejected, changed = rejected + 1, True
                else:
                    kept.append(e)
                    if verdict == "accept":
                        accepted[stem].add(r["index"])
            r["edits"] = kept
        check["articles"] = [r for r in check["articles"]
                             if r["edits"] or r["unreadable_or_missing"]]
        for i, verdicts in per_index.items():
            if "accept" in verdicts and ("skip" in verdicts or None in verdicts):
                mixed.append(f"{stem}:{i}")
        if changed:
            backup = REVIEW_DIR / "backup" / f"{stem}.json"
            backup.parent.mkdir(parents=True, exist_ok=True)
            if not backup.exists():
                backup.write_text(path.read_text())
            path.write_text(json.dumps(check, indent=2) + "\n")
    skipped = sum(1 for v in latest.values() if v == "skip")

    if accepted:
        targets = " ".join(f"{s}:{i}" for s, idx in sorted(accepted.items()) for i in sorted(idx))
        print(f"\nAccepted. Make their edits with:\n\n"
              f"  uv run python src/check_pages.py --apply {targets} --include-held\n")
        print("Then check `git diff issues/` before committing.")
    if mixed:
        print(f"\nWARNING mixed verdicts on {', '.join(mixed)}: --include-held makes ALL held\n"
              "edits of these articles, including the ones you did not accept. Apply them\n"
              "by hand instead (edit the issue JSON or re-review).")
    print(f"\n{rejected} rejected edit(s) pruned from the check files "
          f"(backups in {REVIEW_DIR}/backup/), {skipped} skip(s) left held.")
    write_summary()
    archive = REVIEW_DIR / f"decisions-{time.strftime('%Y%m%d-%H%M%S')}.jsonl"
    DECISIONS_PATH.rename(archive)
    print(f"Report rebuilt ({write_summary.__doc__.split(';')[0].lower()}); "
          f"decisions archived to {archive.name}.")
```

**Step 2: Wire `--finish` into `main`**

After the `args.serve` block, before `ap.error(...)`:

```python
    if args.finish:
        finish()
        return
```

**Step 3: Verify with a hand-written decisions file**

Run against the real queue, testing one REJECT and confirming behaviour end to end:

```bash
# Pick the first real held edit and record a test verdict for it:
uv run python src/review_page_checks.py --list > /tmp/q.json
python3 - <<'EOF'
import json, pathlib
d = json.load(open("/tmp/q.json"))
it = d["items"][0]
path = pathlib.Path("work/review/decisions.jsonl")
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(json.dumps({"stem": it["stem"], "index": it["index"],
                            "find": it["find"], "verdict": "reject"}) + "\n")
print("test verdict:", it["stem"], it["index"], repr(it["find"][:60]))
EOF
# Count the edit's occurrences in its check file before:
python3 -c "
import json; d=json.load(open('/tmp/q.json')); it=d['items'][0]
c=json.load(open(f\"work/page_checks/{it['stem']}.json\"))
print('edits before:', sum(len(r['edits']) for r in c['articles']))"
uv run python src/review_page_checks.py --finish
python3 -c "
import json; d=json.load(open('/tmp/q.json')); it=d['items'][0]
c=json.load(open(f\"work/page_checks/{it['stem']}.json\"))
print('edits after:', sum(len(r['edits']) for r in c['articles']))"
grep -c "HELD" reports/page_checks.md
```

Expected:
- `--finish` prints the apply command only if accepts exist (here: none, so no command), the "1 rejected edit(s) pruned" line, and the archive line.
- Edits count drops by exactly 1; `grep -c HELD reports/page_checks.md` drops from 44 to 43.
- `work/review/backup/<stem>.json` exists and still contains the edit.
- `work/review/decisions.jsonl` no longer exists (archived to `decisions-<timestamp>.jsonl`).

Then **restore** so the real review starts clean:

```bash
# restore the pruned check file from backup and reset the report
STEM=$(python3 -c "import json; print(json.load(open('/tmp/q.json'))['items'][0]['stem'])")
cp work/review/backup/$STEM.json work/page_checks/$STEM.json
uv run python -c "
import sys; sys.path.insert(0, 'src')
from check_pages import write_summary; write_summary()"
grep -c HELD reports/page_checks.md   # expect 44 again
```

(`git diff reports/page_checks.md` should be empty after the restore; if not, `git checkout -- reports/page_checks.md`.)

**Step 4: Commit**

```bash
git add src/review_page_checks.py
git commit -m "Add --finish: prune rejected edits, print apply command"
```

---

### Task 6: End-to-end smoke + README

**Files:**
- Modify: `README.md` (the "Check against the page scans" bullet in the Pipeline section)

**Step 1: Full smoke test**

Run `uv run python src/review_page_checks.py --serve` and click through 5 real
items covering each hold reason (removals, OCR-unsupported additions, the
"occurs exactly once" one — find it with
`uv run python src/review_page_checks.py --list | grep -B2 "occur"`). For each,
confirm the displayed scan page actually shows the cited text. Undo all test
verdicts with `u` (or truncate `work/review/decisions.jsonl`), `Ctrl-C`.

**Step 2: README**

At the end of the "Check against the page scans" bullet (the one ending
"...that check can't tell lost text from bad OCR."), add:

```markdown
   - **Review held edits** (`src/review_page_checks.py --serve`): walks the `HELD` edits from that report in a browser, each beside the scan page it cites, and records accept/reject/skip to `work/review/decisions.jsonl`. `--finish` then prints one `check_pages.py --apply ... --include-held` command for the accepted articles and drops the rejected edits from the check files.
```

**Step 3: Commit**

```bash
git add README.md
git commit -m "Document the page-check review tool in the pipeline section"
```

**Step 4: Final verification**

```bash
git log --oneline -6          # the plan's commits, nothing touching issues/
git status --short | grep -v "^ M issues/" | grep -v "^??"   # nothing unexpected
uv run python -m doctest src/review_page_checks.py && echo "doctests pass"
uv run python src/review_page_checks.py --list | python3 -c "import sys,json; print(json.load(sys.stdin)['total'])"
```

Expected: doctests pass; list prints 44 (or current HELD count); no stray modified files beyond `src/review_page_checks.py`, `README.md`, and this plan.

---

## Execution notes

- After implementation, the real workflow is: `--serve`, review all 44 (or as
  many as desired), `--finish`, run the printed command, `git diff issues/`,
  commit the `issues/` changes (separately from any other work — the existing
  uncommitted `issues/*.json` modifications are the user's own in-flight work,
  do not fold them into tool commits).
- If a future pass wants per-edit applies instead of article-granular
  `--include-held`, that belongs in `check_pages.py` as a new flag, not in this
  tool.
