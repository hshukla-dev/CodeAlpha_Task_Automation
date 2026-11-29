import csv
import io
import os
import re
import shutil
import urllib.request
from datetime import datetime
from flask import Flask, render_template, request, jsonify, Response

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SANDBOX_DIR = os.path.join(BASE_DIR, "demo_workspace")

CATEGORY_MAP = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg"},
    "Documents": {".pdf", ".docx", ".doc", ".txt", ".xlsx", ".csv", ".pptx"},
    "Code": {".py", ".js", ".html", ".css", ".java", ".c", ".cpp", ".json"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
}

SAMPLE_FILES = [
    "sunset_howrah.jpg",
    "ncc_parade_2026.png",
    "dsa_notes_sem3.pdf",
    "portfolio_backup.zip",
    "stock_tracker.py",
    "exam_schedule.xlsx",
    "landing_page.html",
    "receipt_scan.jpeg",
]

activity_log = []


def log_event(tool, detail):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    activity_log.insert(0, {"time": timestamp, "tool": tool, "detail": detail})


def reset_sandbox():
    if os.path.exists(SANDBOX_DIR):
        shutil.rmtree(SANDBOX_DIR)
    os.makedirs(SANDBOX_DIR, exist_ok=True)
    for fname in SAMPLE_FILES:
        with open(os.path.join(SANDBOX_DIR, fname), "w", encoding="utf-8") as f:
            f.write(f"Sample file generated for CodeAlpha Automation Demo: {fname}\n")


def get_sandbox_tree():
    if not os.path.exists(SANDBOX_DIR):
        reset_sandbox()
    tree = {"root_files": [], "folders": {}}
    for entry in sorted(os.listdir(SANDBOX_DIR)):
        full = os.path.join(SANDBOX_DIR, entry)
        if os.path.isfile(full):
            tree["root_files"].append(entry)
        elif os.path.isdir(full):
            tree["folders"][entry] = sorted(os.listdir(full))
    return tree


# Ensure demo workspace exists on startup
reset_sandbox()


@app.route("/")
def index():
    return render_template("index.html", tree=get_sandbox_tree(), logs=activity_log)


@app.route("/api/organize", methods=["POST"])
def api_organize():
    data = request.get_json(silent=True) or {}
    action = data.get("action", "organize")

    if action == "reset":
        reset_sandbox()
        log_event("File Organizer", "Reset demo_workspace with 8 unsorted files.")
        return jsonify({"status": "reset", "moved": 0, "tree": get_sandbox_tree(), "logs": activity_log})

    moved_count = 0
    for item in os.listdir(SANDBOX_DIR):
        src_path = os.path.join(SANDBOX_DIR, item)
        if not os.path.isfile(src_path):
            continue
        ext = os.path.splitext(item)[1].lower()
        target_cat = "Others"
        for cat, extensions in CATEGORY_MAP.items():
            if ext in extensions:
                target_cat = cat
                break
        dest_dir = os.path.join(SANDBOX_DIR, target_cat)
        os.makedirs(dest_dir, exist_ok=True)
        shutil.move(src_path, os.path.join(dest_dir, item))
        moved_count += 1

    log_event("File Organizer", f"Sorted {moved_count} files into categorized folders.")
    return jsonify({"status": "organized", "moved": moved_count, "tree": get_sandbox_tree(), "logs": activity_log})


@app.route("/api/extract_emails", methods=["POST"])
def api_extract_emails():
    data = request.get_json(silent=True) or {}
    raw_text = data.get("text", "")

    pattern = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
    found = re.findall(pattern, raw_text)
    # Preserve order while deduplicating
    unique_emails = list(dict.fromkeys(e.lower() for e in found))

    domains = {}
    for email in unique_emails:
        dom = email.split("@")[1]
        domains[dom] = domains.get(dom, 0) + 1

    log_event("Regex Extractor", f"Extracted {len(unique_emails)} unique email(s) from text.")
    return jsonify({
        "emails": unique_emails,
        "total_matches": len(found),
        "unique_count": len(unique_emails),
        "domains": domains,
        "logs": activity_log,
    })


@app.route("/api/scrape", methods=["POST"])
def api_scrape():
    data = request.get_json(silent=True) or {}
    url = data.get("url", "").strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 CodeAlphaBot/1.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            html = resp.read().decode("utf-8", errors="ignore")

        title_match = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
        title = re.sub(r"\s+", " ", title_match.group(1)).strip() if title_match else "No title found"

        desc_match = re.search(
            r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']',
            html,
            re.IGNORECASE | re.DOTALL,
        )
        description = desc_match.group(1).strip() if desc_match else "No meta description available."

        headings = [
            re.sub(r"<[^>]+>|\s+", " ", h).strip()
            for h in re.findall(r"<h[12][^>]*>(.*?)</h[12]>", html, re.IGNORECASE | re.DOTALL)
        ]
        headings = [h for h in headings if h][:6]

        links = list(dict.fromkeys(re.findall(r'href=["\'](https?://[^"\']+)["\']', html, re.IGNORECASE)))[:10]

        log_event("Web Scraper", f"Scraped '{title[:40]}' from {url}")
        return jsonify({
            "ok": True,
            "url": url,
            "title": title,
            "description": description,
            "headings": headings,
            "links": links,
            "logs": activity_log,
        })
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)})


@app.route("/download_report")
def download_report():
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        "CodeAlpha Python Task Automation - Execution Audit Report",
        f"Generated At: {now}",
        "=" * 58,
    ]
    if not activity_log:
        lines.append("No automation tasks executed in this session yet.")
    else:
        for entry in activity_log:
            lines.append(f"[{entry['time']}] {entry['tool']}: {entry['detail']}")
    lines.append("=" * 58)

    return Response(
        "\n".join(lines),
        mimetype="text/plain",
        headers={"Content-Disposition": "attachment;filename=automation_audit_report.txt"},
    )


if __name__ == "__main__":
    app.run(debug=True)