#!/usr/bin/env python3
"""
Re-OCR PDFs with the hosted PaddleOCR-VL service (AI Studio API).

Submits each PDF as one OCR job, polls until it finishes, then assembles the
per-page markdown results into the repo's "Page N" marker format so
pipeline_common.parse_text_pages() can read them.

Writes to text_paddle/ by default -- this is a pilot output directory and
does not touch text/ (the incumbent OCR lineage). Pass --out-dir text to
replace the incumbents once the engine is adopted.

Requires the `requests` package (not a project dependency -- use
`uv run --with requests`) and a PADDLEOCR_TOKEN env var. Do not commit
the token.

Usage:
    PADDLEOCR_TOKEN=... uv run --with requests python src/ocr_paddle.py 2007_01
    PADDLEOCR_TOKEN=... uv run --with requests python src/ocr_paddle.py \\
        2007_01 1995_05 2002_05
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, os.path.dirname(__file__))
from pipeline_common import PDF_DIR, REPO_ROOT, TEXT_DIR  # noqa: E402

JOB_URL = "https://paddleocr.aistudio-app.com/api/v2/ocr/jobs"
MODEL = "PaddleOCR-VL-1.6"
DEFAULT_OUT_DIR = REPO_ROOT / "text_paddle"

POLL_INTERVAL = 5
POLL_TIMEOUT = 900  # give up on a single job after 15 minutes

OPTIONAL_PAYLOAD = {
    "useDocOrientationClassify": False,
    "useDocUnwarping": False,
    "useChartRecognition": False,
}


def submit_job(pdf_path, token):
    """Upload a PDF and return the jobId."""
    headers = {"Authorization": f"bearer {token}"}
    data = {"model": MODEL, "optionalPayload": json.dumps(OPTIONAL_PAYLOAD)}
    with open(pdf_path, "rb") as f:
        resp = requests.post(JOB_URL, headers=headers, data=data,
                            files={"file": f}, timeout=300)
    if resp.status_code != 200:
        raise RuntimeError(f"submit failed ({resp.status_code}): {resp.text[:500]}")
    return resp.json()["data"]["jobId"]


def poll_job(job_id, token):
    """Poll until the job finishes; return the result JSONL URL."""
    headers = {"Authorization": f"bearer {token}"}
    deadline = time.time() + POLL_TIMEOUT
    last_pages = -1
    while time.time() < deadline:
        try:
            resp = requests.get(f"{JOB_URL}/{job_id}", headers=headers, timeout=60)
            resp.raise_for_status()
        except (requests.ConnectionError, requests.Timeout):
            print("  (transient poll error, retrying...)")
            time.sleep(POLL_INTERVAL)
            continue
        data = resp.json()["data"]
        state = data["state"]
        if state == "done":
            return data["resultUrl"]["jsonUrl"]
        if state == "failed":
            raise RuntimeError(f"job failed: {data.get('errorMsg')}")
        progress = data.get("extractProgress") or {}
        pages = progress.get("extractedPages")
        if pages is not None and pages != last_pages:
            print(f"  {state}: {pages}/{progress.get('totalPages', '?')} pages", flush=True)
            last_pages = pages
        time.sleep(POLL_INTERVAL)
    raise TimeoutError(f"job {job_id} did not finish within {POLL_TIMEOUT}s")


def fetch_pages(jsonl_url):
    """Download the result JSONL and return per-page markdown texts, in order.

    The JSONL has one line per page; each line's result carries a list of
    layoutParsingResults (normally one). Flatten in order, matching how
    the API's own sample code numbers pages.
    """
    resp = requests.get(jsonl_url, timeout=300)
    resp.raise_for_status()
    pages = []
    for line in resp.text.splitlines():
        line = line.strip()
        if not line:
            continue
        result = json.loads(line)["result"]
        for res in result["layoutParsingResults"]:
            pages.append(res["markdown"]["text"])
    return pages


def assemble_marked_text(pages):
    """Join page markdown into the 'Page N' / '---' marker format.

    Numbering follows the result order (i.e. the PDF page order), and empty
    pages are omitted but do not renumber later pages -- same semantics as
    extract_pdf_pages.py.
    """
    parts = []
    for i, page in enumerate(pages, start=1):
        if page.strip():
            parts.append(f"Page {i}\n\n{page.strip()}")
    return "\n\n---\n\n".join(parts)


def ocr_pdf(stem, token, out_dir, force=False):
    """Run one PDF through the API and write text_paddle/{stem}.txt."""
    pdf_path = PDF_DIR / f"{stem}.pdf"
    out_path = out_dir / f"{stem}.txt"
    if not pdf_path.exists():
        print(f"[SKIP] {pdf_path} not found")
        return False
    if out_path.exists() and not force:
        print(f"[SKIP] {out_path} already exists (use --force to overwrite)")
        return False

    print(f"[START] {stem}.pdf")
    job_id = submit_job(pdf_path, token)
    print(f"  job {job_id}")
    jsonl_url = poll_job(job_id, token)
    pages = fetch_pages(jsonl_url)
    full_text = assemble_marked_text(pages)

    out_dir.mkdir(parents=True, exist_ok=True)
    out_path.write_text(full_text)

    incumbent = TEXT_DIR / f"{stem}.txt"
    incumbent_chars = len(incumbent.read_text(errors="replace")) if incumbent.exists() else 0
    print(f"[DONE] {out_path} ({len(full_text)} chars, {len(pages)} result page(s); "
          f"incumbent text/{stem}.txt is {incumbent_chars} chars)")
    return True


def main():
    parser = argparse.ArgumentParser(description="Re-OCR PDFs via the hosted PaddleOCR-VL API")
    parser.add_argument("stems", nargs="+", help="PDF stems to process (e.g., 2007_01 1995_05)")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR,
                        help=f"Output directory (default: {DEFAULT_OUT_DIR})")
    parser.add_argument("--force", action="store_true", help="Overwrite existing output files")
    args = parser.parse_args()

    token = os.environ.get("PADDLEOCR_TOKEN")
    if not token:
        sys.exit("Set PADDLEOCR_TOKEN in the environment (do not commit it)")

    ok = True
    for stem in args.stems:
        ok = ocr_pdf(stem, token, args.out_dir, force=args.force) and ok
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()