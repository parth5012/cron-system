#!/usr/bin/env python
"""
Daily Intelligence Digest
Summarizes KeyNote notes, wiki updates, and content queue at 8:00 AM IST.
"""
import os
import sys
import json
from datetime import datetime, timedelta
from pathlib import Path

def get_today_ist():
    """Get today's date in IST (UTC+5:30)"""
    from datetime import timezone
    ist = timezone(timedelta(hours=5, minutes=30))
    now = datetime.now(ist)
    return now.strftime('%Y-%m-%d'), now.strftime('%Y-%m-%d %H:%M:%S IST')

def scan_content_queue(content_queue_dir):
    """Scan content-queue for new items"""
    items = []
    queue_path = Path(content_queue_dir)
    if queue_path.exists():
        for item in sorted(queue_path.glob('*.md')):
            stat = item.stat()
            # Only items older than 1 day (potential for posting)
            items.append({
                'file': item.name,
                'modified': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M'),
                'status': 'ready' if (datetime.now().timestamp() - stat.st_mtime) > 86400 else 'draft'
            })
    return items

def scan_wiki_updates(wiki_dir, hours=24):
    """Scan wiki for recent updates"""
    updates = []
    wiki_path = Path(wiki_dir)
    if wiki_path.exists():
        cutoff = datetime.now().timestamp() - (hours * 3600)
        for item in wiki_path.glob('*.md'):
            stat = item.stat()
            if stat.st_mtime > cutoff:
                updates.append({
                    'file': item.name,
                    'modified': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M')
                })
    return updates

def scan_keypoint_notes():
    """Scan for keynotes/notes from today"""
    notes = []
    # Check inbox directory for today's items
    inbox_path = Path(os.environ.get('SECONDBRAIN_INBOX', '/home/parth/projects/SecondBrain/inbox'))
    if inbox_path.exists():
        for item in sorted(inbox_path.glob('*.md')):
            stat = item.stat()
            if (datetime.now().timestamp() - stat.st_mtime) < 86400:
                notes.append(item.name)
    return notes

def generate_digest():
    date_str, timestamp = get_today_ist()
    
    content_queue_items = scan_content_queue('/home/parth/projects/SecondBrain/content-queue')
    wiki_updates = scan_wiki_updates('/home/parth/projects/SecondBrain/wiki', hours=24)
    keynotes = scan_keypoint_notes()
    
    digest = {
        'date': date_str,
        'generated_at': timestamp,
        'content_queue_summary': {
            'total_items': len(content_queue_items),
            'ready_to_post': [i for i in content_queue_items if i['status'] == 'ready'][:5]
        },
        'wiki_updates': wiki_updates[:10],
        'today_keynotes': keynotes[:5],
        'suggestions': []
    }
    
    # Generate suggestions based on findings
    if content_queue_items:
        ready = [i for i in content_queue_items if i['status'] == 'ready']
        if ready:
            digest['suggestions'].append(f"Schedule {len(ready)} content items from queue for next-day posting")
    
    if wiki_updates:
        digest['suggestions'].append(f"Review {len(wiki_updates)} wiki updates - opportunity for knowledge distillation blog")
    
    if keynotes:
        digest['suggestions'].append(f"Process {len(keynotes)} today's keynotes into structured notes")
    
    return digest

def main():
    try:
        digest = generate_digest()
        print(json.dumps(digest, indent=2))
        
        # Save to daily digest file
        output_path = Path(f"/home/parth/projects/cron-system/static/daily-digest/{digest['date']}.json")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            json.dump(digest, f, indent=2)
        
        print(f"\nDigest saved to {output_path}")
        return 0
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())