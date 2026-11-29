# CodeAlpha_Task_Automation

An all-in-one Python Task Automation Suite built with Flask and Python standard libraries for my **CodeAlpha Python Programming Internship** (Task 3).

## Features

- **Smart File Organizer:** Automatically sorts unsorted files in `demo_workspace/` into `Images/`, `Documents/`, `Code/`, and `Archives/` folders using `os` and `shutil`.
- **Regex Email Extractor:** Parses raw text using Python `re` to extract and deduplicate email addresses.
- **Web Metadata & Link Scraper:** Fetches live HTML via `urllib.request` to extract the page title, meta description, and outbound links.
- **Automated Activity Audit Log:** Tracks timestamped automation runs and exports a downloadable `automation_audit_report.txt` file.

## How to Run

    pip install flask
    python app.py

Open `[http://127.0.0.1:5000](http://127.0.0.1:5000)` in your browser.
