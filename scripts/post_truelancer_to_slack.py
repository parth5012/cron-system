#!/usr/bin/env python3
"""Post Truelancer opportunities from HTML review to Slack."""
import json
import re
import urllib.request
import urllib.parse
import os
import sys
from pathlib import Path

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
                # Handle redacted tokens
                if token == "***" or token.startswith("***"):
                    return None
                return token
    return None

def parse_html_jobs(html_content):
    """Parse job cards from the HTML review file."""
    jobs = []
    
    # Split by job cards
    card_starts = [m.start() for m in re.finditer(r'<div class="job-card[^"]*" id="card-(\d+)"', html_content)]
    
    for i, start in enumerate(card_starts):
        # Find the end of this card (next card start or end of file)
        end = card_starts[i + 1] if i + 1 < len(card_starts) else len(html_content)
        card_html = html_content[start:end]
        
        # Extract job number
        num_match = re.search(r'id="card-(\d+)"', card_html)
        job_num = num_match.group(1) if num_match else str(i + 1)
        
        # Extract URL and title
        title_match = re.search(r'<a href="([^"]+)"[^>]*>([^<]+)</a>', card_html)
        if title_match:
            url = title_match.group(1)
            title = title_match.group(2).strip()
        else:
            continue
        
        # Extract budget
        budget_match = re.search(r'budget-badge[^>]*>Client: ([^<]+)', card_html)
        budget = budget_match.group(1).strip() if budget_match else "Unknown"
        
        # Extract suggested bid
        bid_match = re.search(r'bid-badge[^>]*>Suggested: ([^<]+)', card_html)
        suggested = bid_match.group(1).strip() if bid_match else "Unknown"
        
        # Extract skills
        skills = re.findall(r'<span class="skill-pill">([^<]+)</span>', card_html)
        
        # Extract description
        desc_match = re.search(r'<p>([^<]{50,200})', card_html)
        description = desc_match.group(1).strip() if desc_match else ""
        
        jobs.append({
            "num": job_num,
            "title": title,
            "url": url,
            "budget": budget,
            "suggested": suggested,
            "skills": skills[:6],
            "description": description[:120]
        })
    
    return jobs

def slack_api_call(bot_token, method, payload):
    """Make a Slack Web API call."""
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

def post_opportunities_to_slack(jobs):
    """Post freelance opportunities to Slack."""
    token = get_slack_token()
    if not token:
        print("ERROR: SLACK_BOT_TOKEN not found or redacted")
        return 0
    
    # Post thread opener
    opener_text = f"📬 Freelance Opportunities Alert\n\nFound {len(jobs)} relevant freelance opportunity(ies) from Truelancer.\n\nTop picks by match score:"
    result = slack_api_call(
        token, "chat.postMessage",
        {"channel": SLACK_CHANNEL_ID, "text": opener_text, "unfurl_links": False}
    )
    
    if not result.get("ok"):
        print(f"Slack thread opener failed: {result.get('error', 'Unknown error')}")
        return 0
    
    thread_ts = result.get("ts", "0")
    posted = 0
    
    # Post each job
    for job in jobs[:10]:  # Top 10 only
        text = f"*#{job['num']}: {job['title']}*\n"
        text += f"> *Budget:* {job['budget']} | *Suggested Bid:* {job['suggested']}USD\n"
        text += f"> *Skills:* {', '.join(job['skills'][:4])}\n"
        if job['description']:
            text += f"\n{job['description']}...\n"
        text += f"\n<{job['url']}|View on Truelancer>"
        
        result = slack_api_call(
            token, "chat.postMessage",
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

def main():
    # Read the HTML review file
    html_path = Path("/home/parth/projects/cron-system/static/bid-review/index.html")
    if not html_path.exists():
        html_path = Path("/home/parth/projects/AI-OS/tmp/bid-review/index.html")
    
    if not html_path.exists():
        print("ERROR: No bid review HTML found")
        sys.exit(1)
    
    html_content = html_path.read_text(encoding="utf-8")
    jobs = parse_html_jobs(html_content)
    
    if not jobs:
        print("No jobs found in HTML")
        sys.exit(1)
    
    print(f"Found {len(jobs)} jobs in HTML review")
    
    posted = post_opportunities_to_slack(jobs)
    print(f"Posted {posted} opportunities to Slack")

if __name__ == "__main__":
    main()