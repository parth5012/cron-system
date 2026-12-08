#!/usr/bin/env python3
"""
freelance_slack_ingest.py
=========================

Scans freelance platform email alerts (Upwork, Fiverr, Freelancer, LinkedIn, Truelancer)
via gmail_freelance_digest.py, and fetches direct postings via freelance_direct_fetcher.py,
dispatching all relevant opportunities to Slack channel C0CFJTEFWUR.
"""

import os
import sys
import json
import subprocess
import time
from pathlib import Path

# Slack configuration
SLACK_CHANNEL_ID = "C0CFJTEFWUR"

def get_slack_token():
    """Get Slack bot token from environment or .env file."""
    token = os.environ.get('SLACK_BOT_TOKEN')
    if token:
        return token

    # Try to read from hermes .env
    hermes_env = Path.home() / ".hermes" / ".env"
    if hermes_env.exists():
        for line in hermes_env.read_text().splitlines():
            if line.strip().startswith("SLACK_BOT_TOKEN="):
                token = line.split("=", 1)[1].strip()
                if token.startswith('"') and token.endswith('"'):
                    token = token[1:-1]
                elif token.startswith("'") and token.endswith("'"):
                    token = token[1:-1]
                if token == "***" or token.startswith("***"):
                    return None
                return token
    return None

def slack_api_call(bot_token, method, payload):
    """Make a Slack Web API call."""
    import urllib.request
    headers = {
        "Authorization": f"Bearer {bot_token}",
        "Content-Type": "application/json",
    }
    url = f"https://slack.com/api/{method}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        return {"ok": False, "error": str(e)}

def post_to_slack_thread(bot_token, jobs, source_name):
    """Post a batch of jobs to Slack in a thread."""
    if not jobs:
        return 0

    # Post thread opener
    opener_text = f"📬 Freelance Opportunities Alert ({source_name})\n\nFound {len(jobs)} relevant freelance opportunity(ies).\n\nTop picks by match score:"
    result = slack_api_call(
        bot_token, "chat.postMessage",
        {"channel": SLACK_CHANNEL_ID, "text": opener_text, "unfurl_links": False}
    )

    if not result.get("ok"):
        print(f"Slack thread opener failed: {result.get('error', 'Unknown error')}")
        return 0

    thread_ts = result.get("ts", "0")
    posted = 0

    # Post each job
    for job in jobs[:15]:  # Top 15 per source
        text = f"*{job['title']}*\n"
        if job.get('budget'):
            text += f"> *Budget:* {job['budget']}\n"
        if job.get('skills'):
            text += f"> *Skills:* {job['skills']}\n"
        if job.get('description'):
            text += f"\n{job['description'][:200]}...\n"
        text += f"\n<{job['url']}|View on {job.get('platform', 'Platform')}>"

        result = slack_api_call(
            bot_token, "chat.postMessage",
            {
                "channel": SLACK_CHANNEL_ID,
                "thread_ts": thread_ts,
                "text": text,
                "unfurl_links": False,
            }
        )

        if result.get("ok"):
            posted += 1
        else:
            print(f"Slack post failed: {result.get('error', 'Unknown error')}")

    return posted

def run_email_digest_dryrun():
    """Run the email digest script in dry-run mode and return relevant jobs."""
    script_path = Path(__file__).resolve().parent / "gmail_freelance_digest.py"
    if not script_path.exists():
        print("ERROR: gmail_freelance_digest.py not found")
        return []

    try:
        res = subprocess.run(
            [sys.executable, str(script_path), "--limit", "50"],
            capture_output=True,
            text=True,
            timeout=60
        )
        print(f"Email digest output:\n{res.stdout}")
        if res.stderr:
            print(f"Email digest stderr:\n{res.stderr}")
        
        # Parse the dry-run output to extract job info
        jobs = []
        # The dry-run prints lines like "    -> would post: [Project Title] (score X)"
        for line in res.stdout.splitlines():
            if "would post:" in line and "score" in line:
                # Extract title and score
                import re
                match = re.search(r'would post:\s*(.+?)\s*\(score\s*(\d+)\)', line)
                if match:
                    title = match.group(1).strip()
                    score = int(match.group(2))
                    jobs.append({
                        "title": title,
                        "score": score,
                        "platform": "Email Alert",
                        "url": "",  # Would need full email to get link
                        "budget": "",
                        "skills": "",
                        "description": ""
                    })
        return jobs
    except Exception as e:
        print(f"Failed to run email digest: {e}")
        return []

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
            timeout=60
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

def main():
    print("=" * 60)
    print("FREELANCE SLACK INGEST - Starting")
    print("=" * 60)

    bot_token = get_slack_token()
    if not bot_token:
        print("ERROR: SLACK_BOT_TOKEN not found or redacted")
        print("Cannot post to Slack. Exiting.")
        sys.exit(1)

    total_posted = 0

    # 1. Run Email Digest (dry-run to collect data)
    print("\n[1/2] Scanning Gmail for freelance email alerts...")
    email_jobs = run_email_digest_dryrun()
    if email_jobs:
        posted = post_to_slack_thread(bot_token, email_jobs, "Gmail Alerts")
        total_posted += posted
        print(f"Posted {posted} email alert opportunities to Slack")
    else:
        print("No relevant email alerts found")

    time.sleep(1)  # Rate limit

    # 2. Run Direct Platform Fetcher (dry-run to collect data)
    print("\n[2/2] Fetching from direct freelance platforms...")
    direct_jobs = run_direct_fetcher_dryrun()
    if direct_jobs:
        posted = post_to_slack_thread(bot_token, direct_jobs, "Direct Platforms")
        total_posted += posted
        print(f"Posted {posted} direct platform opportunities to Slack")
    else:
        print("No relevant direct platform opportunities found")

    print("\n" + "=" * 60)
    print(f"FREELANCE SLACK INGEST - Complete")
    print(f"Total opportunities posted to Slack: {total_posted}")
    print("=" * 60)

if __name__ == "__main__":
    main()