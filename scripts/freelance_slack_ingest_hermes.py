#!/usr/bin/env python3
"""
freelance_slack_ingest_hermes.py
=================================

Scans freelance platform opportunities (via direct fetcher),
scores them against Parth's relevance profile, and posts to Slack
channel C0CFJTEFWUR using hermes send.
"""

import os
import sys
import json
import subprocess
import time
from pathlib import Path

SLACK_CHANNEL_ID = "freelance-bid"  # Uses hermes send alias

def run_direct_fetcher_dryrun():
    """Run the direct fetcher script in dry-run mode and return relevant jobs."""
    script_path = Path(__file__).resolve().parent / "freelance_direct_fetcher.py"
    if not script_path.exists():
        print("ERROR: freelance_direct_fetcher.py not found")
        return []

    try:
        res = subprocess.run(
            [sys.executable, str(script_path)],
            capture_output=True,
            text=True,
            timeout=120
        )
        print(f"Direct fetcher output:\n{res.stdout}")
        if res.stderr:
            print(f"Direct fetcher stderr:\n{res.stderr}")

        # Parse the dry-run output to extract job info
        jobs = []
        import re
        for line in res.stdout.splitlines():
            if "Match [" in line and "]:" in line:
                match = re.search(r'Match\s*\[(\d+)\]:\s*(.+?)\s*\(URL:\s*(.+?)\)', line)
                if match:
                    score = int(match.group(1))
                    title = match.group(2).strip()
                    url = match.group(3).strip()
                    jobs.append({
                        "title": title,
                        "score": score,
                        "platform": "Direct Platform",
                        "url": url,
                        "budget": "",
                        "skills": "",
                        "description": ""
                    })
        return jobs
    except Exception as e:
        print(f"Failed to run direct fetcher: {e}")
        return []

def format_slack_message(jobs, source_name):
    """Format jobs into a Slack message."""
    if not jobs:
        return None

    # Sort by score descending
    jobs.sort(key=lambda x: x.get("score", 0), reverse=True)

    lines = [
        f"📬 Freelance Opportunities Alert ({source_name})",
        f"",
        f"Found {len(jobs)} relevant freelance opportunity(ies).",
        f"",
        f"Top picks by match score:",
        f""
    ]

    for i, job in enumerate(jobs[:15], 1):
        title = job.get('title', 'Untitled')
        score = job.get('score', 0)
        url = job.get('url', '')
        platform = job.get('platform', 'Platform')

        lines.append(f"{i}. *{title}* (Score: {score})")
        lines.append(f"   Platform: {platform}")
        lines.append(f"   <{url}|View Opportunity>")
        lines.append("")

    return "\n".join(lines)

def send_to_slack(message):
    """Send message to Slack using hermes send."""
    if not message:
        return False

    try:
        # Write message to temp file and send
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
            f.write(message)
            temp_path = f.name

        result = subprocess.run(
            ["hermes", "send", "--to", f"slack:{SLACK_CHANNEL_ID}", "--subject", "Freelance Ingest", "--file", temp_path],
            capture_output=True,
            text=True,
            timeout=30
        )

        os.unlink(temp_path)

        if result.returncode == 0:
            print("Successfully posted to Slack")
            return True
        else:
            print(f"Failed to post to Slack: {result.stderr}")
            return False
    except Exception as e:
        print(f"Error sending to Slack: {e}")
        return False

def main():
    print("=" * 60)
    print("FREELANCE SLACK INGEST (Hermes) - Starting")
    print("=" * 60)

    total_posted = 0

    # 1. Run Direct Platform Fetcher (dry-run to collect data)
    print("\n[1/1] Fetching from direct freelance platforms...")
    direct_jobs = run_direct_fetcher_dryrun()

    if direct_jobs:
        message = format_slack_message(direct_jobs, "Direct Platforms (PeoplePerHour RSS, Truelancer __NEXT_DATA__, Internshala)")
        if message and send_to_slack(message):
            total_posted += 1
        print(f"Posted {len(direct_jobs)} direct platform opportunities to Slack")
    else:
        print("No relevant direct platform opportunities found")

    print("\n" + "=" * 60)
    print(f"FREELANCE SLACK INGEST - Complete")
    print(f"Total batches posted to Slack: {total_posted}")
    print("=" * 60)

if __name__ == "__main__":
    main()