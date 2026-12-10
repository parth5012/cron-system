#!/usr/bin/env python3
"""
Convert Twitter draft markdown files to JSON for the review dashboard.
The draft files are full YAML documents (single --- at top, no closing ---).
"""
import os
import json
import glob
import yaml
from pathlib import Path
from datetime import datetime

SECONDBRAIN_ROOT = Path("/home/parth/projects/SecondBrain")
CONTENT_QUEUE = SECONDBRAIN_ROOT / "content-queue"
OUTPUT_DIR = Path("/home/parth/projects/cron-system/static/twitter-drafts")
OUTPUT_FILE = OUTPUT_DIR / "latest.json"

def find_latest_draft():
    files = glob.glob(str(CONTENT_QUEUE / "*_twitter-research.md"))
    if not files:
        return None
    files.sort(key=os.path.getmtime, reverse=True)
    return Path(files[0])

def main():
    draft_file = find_latest_draft()
    if not draft_file:
        print("No draft files found")
        return 1

    print(f"Processing: {draft_file}")

    content = draft_file.read_text()

    # Strip leading --- if present
    if content.startswith('---'):
        content = content[3:].lstrip('\n')

    # Parse entire file as YAML
    try:
        data = yaml.safe_load(content)
    except yaml.YAMLError as e:
        print(f"YAML parse error: {e}")
        return 1

    if not data:
        print("Empty YAML")
        return 1

    print(f"Keys found: {list(data.keys())}")

    # Extract post_options
    posts = data.get('post_options', [])
    if not posts:
        print("No post_options found in YAML")
        return 1

    print(f"Found {len(posts)} posts in post_options")

    # Clean up posts
    cleaned_posts = []
    for p in posts:
        if isinstance(p, dict) and p.get('angle'):
            cleaned_posts.append({
                'angle': str(p.get('angle', '')),
                'description': str(p.get('description', '')),
                'content': str(p.get('content', '')).strip()
            })

    if not cleaned_posts:
        print("No valid posts after cleaning")
        return 1

    # Build output
    output = {
        'date': str(data.get('date', datetime.now().strftime('%Y-%m-%d'))),
        'source': data.get('source', ''),
        'topics': data.get('topics', []),
        'research_summary': data.get('research_summary', ''),
        'post_options': cleaned_posts,
        'posts_generated': len(cleaned_posts),
        'status': data.get('status', 'staged'),
        'updated_at': datetime.now().isoformat()
    }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(json.dumps(output, indent=2))
    print(f"✅ Written {len(cleaned_posts)} posts to {OUTPUT_FILE}")

    dated_file = OUTPUT_DIR / f"{output['date']}.json"
    dated_file.write_text(json.dumps(output, indent=2))
    print(f"✅ Historical copy: {dated_file}")

    return 0

if __name__ == '__main__':
    exit(main())