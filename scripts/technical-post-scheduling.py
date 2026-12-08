#!/usr/bin/env python
"""
Technical Post Scheduling
Schedules technical posts for next-day X/Twitter publication at 6:00 PM IST daily.
"""
import os
import sys
import json
from datetime import datetime, timedelta
from pathlib import Path

def get_tomorrow_date():
    """Get tomorrow's date in IST format"""
    from datetime import timezone
    ist = timezone(timedelta(hours=5, minutes=30))
    tomorrow = datetime.now(ist) + timedelta(days=1)
    return {
        'date': tomorrow.strftime('%Y-%m-%d'),
        'iso': tomorrow.strftime('%Y-%m-%dT%H:%M:%S%z')
    }

def get_content_queue():
    """Get list of content items ready for scheduling"""
    queue_path = Path('/home/parth/projects/SecondBrain/content-queue')
    items = []
    
    if queue_path.exists():
        for item in queue_path.glob('*.md'):
            stat = item.stat()
            # Items older than 4 hours are ready for scheduling
            if (datetime.now().timestamp() - stat.st_mtime) > 14400:
                items.append({
                    'path': str(item),
                    'name': item.stem,
                    'modified': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M'),
                    'ready': True
                })
    
    return sorted(items, key=lambda x: x['modified'], reverse=True)

def create_post_schedule(content_items, count=3):
    """Create a schedule for tomorrow's posts"""
    tomorrow = get_tomorrow_date()
    
    # Filter for technical content
    technical_keywords = ['ai', 'langgraph', 'langchain', 'rag', 'fastapi', 'python', 
                          'backend', 'ml', 'agent', 'research', 'technical']
    
    scheduled = []
    for item in content_items[:count * 2]:  # Look at last 6 items
        name_lower = item['name'].lower()
        if any(kw in name_lower for kw in technical_keywords):
            post = {
                'scheduled_date': tomorrow['date'],
                'post_time': '09:00 IST',  # Prime posting time
                'title': item['name'].replace('_', ' ').replace('-', ' ').title(),
                'content_path': item['path'],
                'hashtags': ['#AI', '#LangChain', '#AIEngineering'],
                'status': 'scheduled'
            }
            scheduled.append(post)
            
            if len(scheduled) >= count:
                break
    
    return scheduled, tomorrow

def generate_schedule_report():
    content_items = get_content_queue()
    scheduled_posts, tomorrow = create_post_schedule(content_items)
    
    report = {
        'schedule_date': tomorrow['date'],
        'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S IST'),
        'total_content_items': len(content_items),
        'scheduled_posts': scheduled_posts,
        'count': len(scheduled_posts)
    }
    
    return report

def main():
    try:
        report = generate_schedule_report()
        
        print(f"Technical Post Schedule - {report['generated_at']}")
        print(f"Scheduled for: {report['schedule_date']}")
        print(f"Posts scheduled: {report['count']}")
        print()
        
        for post in report['scheduled_posts']:
            print(f"- {post['title']} @ {post['post_time']}")
            print(f"  {post['content_path']}")
        
        # Save schedule
        output_path = Path(f"/home/parth/projects/cron-system/static/post-schedule/{report['schedule_date']}.json")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"\nSchedule saved to {output_path}")
        return 0
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())