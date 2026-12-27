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
import difflib
import json
import os
import re
import sys
import threading
import time
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, os.path.dirname(__file__))
from check_pages import (  # noqa: E402
    CHECKS_DIR, DPI, PDF_DIR, RENDER_LOCK, load_issue, page_count, review_edits, write_summary)
from extract_pdf_pages import render_page_png  # noqa: E402
from fidelity import IssueSource  # noqa: E402
from pipeline_common import TEXT_DIR, WORK_DIR  # noqa: E402

REVIEW_DIR = WORK_DIR / "review"
CACHE_DIR = REVIEW_DIR / "cache"
DECISIONS_PATH = REVIEW_DIR / "decisions.jsonl"
DECISION_LOCK = threading.Lock()


def word_diff(old, new):
    r"""Align two strings word for word as (tag, text) runs.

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
    >>> "".join(t for _, t in word_diff("\n\nabc ", "abc "))
    '\n\nabc '
    >>> "".join(t for tag, t in word_diff("one two  three", "one three") if tag in ("eq", "ins"))
    'one three'
    >>> word_diff("", "")
    []
    """
    old_t, new_t = re.findall(r"\S+\s*|\s+", old), re.findall(r"\S+\s*|\s+", new)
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
            text_path = TEXT_DIR / f"{check['stem']}.txt"
            if not text_path.exists():
                raise FileNotFoundError(f"text/{check['stem']}.txt")
            if not text_path.read_text(errors="replace").strip():
                raise ValueError(f"text/{check['stem']}.txt is empty")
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
                    "diff": word_diff(e["find"], e["replace"]),
                    "note": r.get("unreadable_or_missing", ""),
                    "page_count": pages_total,
                })
    return queue, unreviewable


STEM_RE = re.compile(r"\d{4}_\d{2}")


# Each verdict is one JSON line: stem/index/find + verdict + local timestamp.
def record_decision(d):
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    d = {**d, "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    with DECISION_LOCK:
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
    with DECISION_LOCK:
        if not DECISIONS_PATH.exists():
            return
        lines = [l for l in DECISIONS_PATH.read_text().splitlines(keepends=True) if l.strip()]
        if lines:
            tmp = DECISIONS_PATH.with_suffix(".tmp")  # same dir, so os.replace is atomic
            tmp.write_text("".join(lines[:-1]))
            os.replace(tmp, DECISIONS_PATH)


def page_png(stem, n):
    if not STEM_RE.fullmatch(stem):
        raise ValueError("bad stem")
    cache = CACHE_DIR / f"{stem}_{n:02}_{DPI}.png"
    if not cache.exists():
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        with RENDER_LOCK:  # PDFium is not thread-safe (check_pages.py has the same rule)
            # Cited pages are 1-based; PDFium indexing is 0-based
            # (check_pages.check_issue renders pdf[0] as "01.png").
            render_page_png(PDF_DIR / f"{stem}.pdf", n - 1, cache, dpi=DPI)
    return cache


class ReviewHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"  # keep-alive; _send always sets Content-Length

    def _send(self, body, content_type="application/json", status=200, headers=None):
        data = body if isinstance(body, bytes) else body.encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parts = urlsplit(self.path)
        path, q = parts.path, parse_qs(parts.query)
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
                cache = CACHE_DIR / f"{stem}_{n:02}_{DPI}.png"
                try:
                    cache = page_png(stem, n)
                except (FileNotFoundError, ValueError):
                    raise  # missing PDF or bad stem stays a 404
                except Exception:
                    cache.unlink(missing_ok=True)  # drop the partial render, if any
                    self._send(b"render failed", "text/plain", 500)
                    return
                self._send(cache.read_bytes(), "image/png",
                           headers={"Cache-Control": "max-age=3600"})
            except (KeyError, ValueError, FileNotFoundError):
                self._send(b"not found", "text/plain", 404)
        else:
            self._send(b"not found", "text/plain", 404)

    def do_POST(self):
        path = urlsplit(self.path).path
        try:
            length = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(length)) if length else {}
        except (json.JSONDecodeError, TypeError, ValueError):
            self._send(b"bad request", "text/plain", 400)
            return
        if path == "/api/decision":
            if any(k not in body for k in ("stem", "index", "find", "verdict")):
                self._send(b"missing field", "text/plain", 400)
                return
            if not isinstance(body["index"], int) or isinstance(body["index"], bool):
                self._send(b"index must be an int", "text/plain", 400)
                return
            d = {k: body[k] for k in ("stem", "index", "find", "verdict")}
            if d["verdict"] not in ("accept", "reject", "skip"):
                self._send(b"bad verdict", "text/plain", 400)
                return
            key = (d["stem"], d["index"], d["find"])
            if key not in self.server.queue_keys:
                self._send(b"edit not in queue", "text/plain", 404)
                return
            record_decision(d)
            self.server.decided.add(key)
            self._send(json.dumps({"ok": True}))
        elif path == "/api/undo":
            undo_last()
            self.server.decided = set(load_decisions())
            self._send(json.dumps({"ok": True}))
        else:
            self._send(b"not found", "text/plain", 404)

    def log_message(self, fmt, *args):
        pass  # keep the terminal for finish output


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
  #noscan { color:#eee; padding:2rem; font-size:18px; }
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
  <div id="scan"><img id="img" alt="scan"><div id="noscan" hidden>scan not found (no PDF for this issue)</div></div>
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
let items = [], i = 0, total = 0, remaining = 0, zoom = 60, busy = false;
const $ = id => document.getElementById(id);

async function load(startAt) {
  const d = await (await fetch("/api/queue")).json();
  items = d.items; total = d.total; remaining = d.remaining; i = startAt || 0;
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
  $("done").hidden = true;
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
  $("progress").textContent = (total - remaining) + " / " + total + " decided";
  setPage(pn);
}
let page = 1, pageCount = 1;
function noScan() { return items[i] && items[i].page_count === 0; }
function setPage(n) {
  pageCount = items[i] ? Math.max(items[i].page_count, 1) : 1;
  if (noScan()) {  // missing PDF: nothing to render, but the edit stays verdict-able
    page = 1;
    $("img").style.display = "none";
    $("pageNo").textContent = " no scan ";
    $("noscan").hidden = false;
    return;
  }
  $("noscan").hidden = true;
  $("img").style.display = "";
  page = Math.min(Math.max(n, 1), pageCount);
  $("pageNo").textContent = " " + page + "/" + pageCount + " ";
  $("img").src = "/page?stem=" + items[i].stem + "&page=" + page;
  $("img").style.width = zoom + "%";
}
function setZoom(z) { zoom = Math.min(Math.max(z, 20), 300); if (items[i]) setPage(page); }
function mainOff() { for (const id of ["find","replace","held","reason"]) $(id).textContent = ""; $("note").hidden = true; }
async function verdict(v) {
  if (busy || !items[i]) return;
  busy = true;
  try {
    const it = items[i];
    const resp = await fetch("/api/decision", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({stem: it.stem, index: it.index, find: it.find, verdict: v})})
      .catch(() => { $("reason").textContent = "server unreachable"; });
    if (!resp) return;  // fetch itself failed; reason already shown
    if (!resp.ok) { $("reason").textContent = "decision failed: " + resp.status; return; }
    const p = items.indexOf(it);
    if (p >= 0) { remaining--; items.splice(p, 1); }
    if (i >= items.length) i = items.length - 1;
    if (i < 0) i = 0;
    show();
  } finally {
    busy = false;
  }
}
async function undo() {
  if (busy) return;
  busy = true;
  try {
    const ok = await fetch("/api/undo", {method: "POST"})
      .catch(() => { $("reason").textContent = "server unreachable"; });
    if (!ok) return;  // fetch itself failed; reason already shown
    await load(i);
  } finally {
    busy = false;
  }
}
$("accept").onclick = () => verdict("accept");
$("reject").onclick = () => verdict("reject");
$("skip").onclick = () => verdict("skip");
$("undo").onclick = undo;
$("prevE").onclick = () => { if (i > 0) i--; show(); };
$("nextE").onclick = () => { if (i < items.length - 1) i++; show(); };
$("prevP").onclick = () => { if (!items[i]) return; if (!noScan()) setPage(page - 1); };
$("nextP").onclick = () => { if (!items[i]) return; if (!noScan()) setPage(page + 1); };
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


def serve(port):
    queue, unreviewable = build_queue()
    server = ThreadingHTTPServer(("127.0.0.1", port), ReviewHandler)
    server.queue, server.unreviewable = queue, unreviewable
    server.decided = set(load_decisions())
    server.queue_keys = {(it["stem"], it["index"], it["find"]) for it in queue}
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
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("stopped")


def finish():
    latest = load_decisions()
    if not latest:
        print(f"no decisions yet (nothing read from {DECISIONS_PATH})")
        return
    held_keys = {(it["stem"], it["index"], it["find"]) for it in build_queue()[0]}
    by_stem = defaultdict(dict)  # stem -> {find: (index, verdict)}
    for (stem, index, find), verdict in latest.items():
        by_stem[stem][find] = (index, verdict)

    accepted, rejected, skipped = defaultdict(set), 0, 0
    mixed, matched = [], set()
    for stem, decisions in sorted(by_stem.items()):
        path = CHECKS_DIR / f"{stem}.json"
        try:
            check = json.loads(path.read_text())
            changed = False
            per_index = defaultdict(set)
            for r in check["articles"]:
                kept = []
                for e in r["edits"]:
                    # Identity is (stem, article index, find): two held edits on one
                    # article sharing an identical find string would share a verdict
                    # and both be pruned/accepted together. review_edits can't place
                    # duplicates anyway ("text to find does not occur exactly once"),
                    # so a collision means the edits were already indistinguishable.
                    key = (stem, r["index"], e["find"])
                    verdict = latest.get(key)
                    if key in held_keys:
                        per_index[r["index"]].add(verdict)
                    if verdict is not None:
                        matched.add(key)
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
                    mixed.append((stem, i))
            if changed:
                backup = REVIEW_DIR / "backup" / f"{stem}.json"
                backup.parent.mkdir(parents=True, exist_ok=True)
                if not backup.exists():
                    backup.write_text(path.read_text())
                tmp = path.with_suffix(".tmp")  # same dir, so os.replace is atomic
                tmp.write_text(json.dumps(check, indent=2) + "\n")
                os.replace(tmp, path)
        except Exception as e:
            print(f"\n{stem}: couldn't process its check file ({e}); this stem was "
                  "skipped and its decisions stay outstanding.\n"
                  f"Earlier stems may already have been pruned "
                  f"(backups in {REVIEW_DIR}/backup/).\n"
                  "Decisions were NOT archived -- fix the file and re-run --finish.")
            return
    mixed_set = set(mixed)
    skipped = sum(1 for v in latest.values() if v == "skip")

    if accepted:
        clean = {s: sorted(i for i in idx if (s, i) not in mixed_set)
                 for s, idx in accepted.items()}
        clean = {s: idx for s, idx in clean.items() if idx}
        if clean:
            targets = " ".join(f"{s}:{i}" for s, idx in sorted(clean.items()) for i in idx)
            print(f"\nAccepted. Make their edits with:\n\n"
                  f"  uv run python src/check_pages.py --apply {targets} --include-held\n")
            print("Then check `git diff issues/` before committing.")
    if mixed:
        mixed_names = ", ".join(f"{s}:{i}" for s, i in mixed)
        print(f"\nWARNING mixed verdicts on {mixed_names}: --include-held makes ALL held\n"
              "edits of these articles, including the ones you did not accept. Apply them\n"
              "by hand instead (edit the issue JSON or re-review).")
    orphans = set(latest) - matched
    if orphans:
        print(f"\n{len(orphans)} decision(s) matched nothing in the check files")
    undecided = len(held_keys - set(latest))
    tally = f"{skipped} skip(s) recorded"
    if undecided:
        tally += f", {undecided} held edit(s) left undecided"
    print(f"\n{rejected} rejected edit(s) pruned from the check files "
          f"(backups in {REVIEW_DIR}/backup/), {tally}.")
    write_summary()
    archive = REVIEW_DIR / f"decisions-{time.strftime('%Y%m%d-%H%M%S')}.jsonl"
    DECISIONS_PATH.rename(archive)
    print(f"Report rebuilt (reports/page_checks.md); decisions archived to {archive.name}.")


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
    if args.serve:
        serve(args.port)
        return
    if args.finish:
        finish()
        return
    ap.error("pass --list, --serve or --finish")


if __name__ == "__main__":
    main()
