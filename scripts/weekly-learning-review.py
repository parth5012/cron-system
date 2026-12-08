#!/usr/bin/env python
"""
Weekly Learning Review
Generates weekly study summary from daily-log.md every Sunday 7:00 PM IST.
"""
import os
import sys
import json
from datetime import datetime, timedelta
from pathlib import Path

def get_week_start():
    """Get the Monday of the current week in IST"""
    from datetime import timezone
    ist = timezone(timedelta(hours=5, minutes=30))
    now = datetime.now(ist)
    # Get Monday of current week
    days_since_monday = now.weekday()
    monday = now - timedelta(days=days_since_monday)
    return monday.strftime('%Y-%m-%d'), now.strftime('%Y-%m-%d %H:%M:%S IST')

def parse_daily_log(log_path):
    """Parse a daily log markdown file"""
    try:
        with open(log_path, 'r') as f:
            content = f.read()
        
        # Extract key sections
        sections = {}
        
        # Find key accomplishments
        if 'Accomplishments' in content:
            acc_start = content.find('Accomplishments')
            acc_end = content.find('---', acc_start) if '---' in content[acc_start:] else content.find('##', acc_start + 1)
            if acc_end == -1:
                acc_end = len(content)
            sections['accomplishments'] = content[acc_start:acc_end].strip()
        
        # Find key learnings
        if 'Learning' in content or 'Key Takeaway' in content:
            learn_start = content.find('Learning')
            if learn_start == -1:
                learn_start = content.find('Key Takeaway')
            learn_end = content.find('---', learn_start) if '---' in content[learn_start:] else content.find('##', learn_start + 1)
            if learn_end == -1:
                learn_end = len(content)
            sections['learning'] = content[learn_start:learn_end].strip()
        
        # Find key insights
        if 'Insight' in content or 'Note' in content:
            note_start = content.find('Insight')
            if note_start == -1:
                note_start = content.find('Note')
            note_end = content.find('---', note_start) if '---' in content[note_start:] else len(content)
            sections['insights'] = content[note_start:note_end].strip()
        
        return sections
    except Exception as e:
        return {'error': str(e)}

def generate_weekly_review():
    week_start, timestamp = get_week_start()
    
    daily_log_dir = '/home/parth/projects/SecondBrain/daily-log'
    log_path = Path(daily_log_dir)
    
    week_summary = {
        'week_of': week_start,
        'generated_at': timestamp,
        'days': [],
        'themes': [],
        'progress': {}
    }
    
    # Process logs from Monday to today
    start_date = datetime.strptime(week_start, '%Y-%m-%d')
    today = datetime.now()
    
    current = start_date
    while current <= today:
        day_str = current.strftime('%Y-%m-%d')
        log_file = log_path / f"{day_str}.md"
        
        if log_file.exists():
            day_data = parse_daily_log(log_file)
            day_data['date'] = day_str
            week_summary['days'].append(day_data)
        
        current += timedelta(days=1)
    
    # Extract themes from accomplishments
    all_accomplishments = []
    for day in week_summary['days']:
        if 'accomplishments' in day:
            all_accomplishments.append(day['accomplishments'])
    
    week_summary['themes'] = list(set([
        line.strip().lstrip('- ') 
        for acc in all_accomplishments 
        for line in acc.split('\n') 
        if line.strip() and not line.startswith('---')
    ]))[:10]
    
    # Calculate progress
    total_days = len(week_summary['days'])
    productive_days = sum(1 for d in week_summary['days'] if 'accomplishments' in d and d['accomplishments'])
    
    week_summary['progress'] = {
        'days_logged': total_days,
        'productive_days': productive_days,
        'completion_rate': f"{(productive_days/total_days*100):.1f}%" if total_days > 0 else "0%"
    }
    
    return week_summary

def main():
    try:
        review = generate_weekly_review()
        print(json.dumps(review, indent=2))
        
        # Save to weekly review file
        output_path = Path(f"/home/parth/projects/cron-system/static/weekly-review/{review['week_of']}-review.json")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            json.dump(review, f, indent=2)
        
        print(f"\nWeekly review saved to {output_path}")
        return 0
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())