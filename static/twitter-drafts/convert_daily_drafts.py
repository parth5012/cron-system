#!/usr/bin/env python3
"""
convert_daily_drafts.py - Convert daily markdown drafts to JSON for dashboard
"""
import json
import re
from datetime import datetime
from pathlib import Path

SECONDBRAIN_ROOT = Path("/home/parth/projects/SecondBrain")
CONTENT_QUEUE = SECONDBRAIN_ROOT / "content-queue"
DASHBOARD_DIR = Path("/home/parth/projects/cron-system/static/twitter-drafts")

def parse_markdown_drafts(md_file: Path):
    """Parse the markdown draft file and extract posts."""
    content = md_file.read_text()
    
    # Extract frontmatter
    frontmatter = {}
    if content.startswith('---'):
        parts = content.split('---', 2)
        if len(parts) >= 3:
            for line in parts[1].strip().split('\n'):
                if ':' in line:
                    key, val = line.split(':', 1)
                    frontmatter[key.strip()] = val.strip()
            content = parts[2]
    
    # Extract posts from ## Draft Posts section
    posts = []
    if '## Draft Posts' in content:
        posts_section = content.split('## Draft Posts')[1]
        # Find all ### numbered posts
        post_blocks = re.split(r'\n### \d+\. ', posts_section)
        for block in post_blocks[1:]:  # Skip first empty
            lines = block.strip().split('\n')
            if not lines:
                continue
            angle = lines[0].strip()
            description = ""
            for line in lines[1:]:
                if line.startswith('- '):
                    description = line[2:].strip()
                    break
            posts.append({
                'angle': angle,
                'description': description,
                'content': ''  # Will be filled from generate script
            })
    
    return frontmatter, posts

def find_latest_draft():
    """Find the latest twitter-research.md file."""
    drafts = list(CONTENT_QUEUE.glob("*_twitter-research.md"))
    if not drafts:
        return None
    # Sort by date in filename
    drafts.sort(key=lambda x: x.stem.split('_')[0], reverse=True)
    return drafts[0]

def load_generated_json(date_str: str):
    """Try to load the generated JSON from the social bot pipeline."""
    # The generate script outputs to content queue but we need the full data
    # Let's regenerate from the markdown + enhance with full content
    md_file = CONTENT_QUEUE / f"{date_str}_twitter-research.md"
    if not md_file.exists():
        return None
    
    frontmatter, posts = parse_markdown_drafts(md_file)
    
    # Generate full content for each post (we need the original content)
    # Since we don't have it in markdown, we'll use description as content
    # In production, the generate script should also output JSON
    for post in posts:
        post['content'] = post['description']  # Fallback
    
    return {
        'date': date_str,
        'source': frontmatter.get('source', 'daily-content-pipeline'),
        'topics': frontmatter.get('topics', '').split(', ') if frontmatter.get('topics') else [],
        'research_summary': frontmatter.get('research_summary', ''),
        'status': frontmatter.get('status', 'ready'),
        'post_options': posts,
        'posts_generated': len(posts),
        'updated_at': datetime.now().isoformat()
    }

def main():
    # Find latest draft
    latest_md = find_latest_draft()
    if not latest_md:
        print("No draft files found")
        return
    
    date_str = latest_md.stem.split('_')[0]
    print(f"Processing draft for {date_str}")
    
    # Try to load existing generated data
    data = load_generated_json(date_str)
    
    if not data:
        print("No data to convert")
        return
    
    # Write JSON for dashboard
    json_file = DASHBOARD_DIR / f"{date_str}.json"
    latest_file = DASHBOARD_DIR / "latest.json"
    
    with open(json_file, 'w') as f:
        json.dump(data, f, indent=2)
    
    with open(latest_file, 'w') as f:
        json.dump(data, f, indent=2)
    
    print(f"Converted {data['posts_generated']} posts to {json_file}")
    print(f"Updated {latest_file}")

if __name__ == '__main__':
    main()
