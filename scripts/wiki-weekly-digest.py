#!/usr/bin/env python
"""
Wiki Weekly Digest
Generates weekly summary of wiki updates every Sunday 8:00 PM IST.
"""
import os
import sys
import json
from datetime import datetime, timedelta
from pathlib import Path

def get_week_start():
    """Get the Monday of the current week"""
    now = datetime.now()
    days_since_monday = now.weekday()
    monday = now - timedelta(days=days_since_monday)
    return monday.strftime('%Y-%m-%d'), now.strftime('%Y-%m-%d %H:%M:%S IST')

def scan_recent_wiki_changes(wiki_dir, days=7):
    """Scan wiki for files changed in the last N days"""
    changes = []
    wiki_path = Path(wiki_dir)
    
    if not wiki_path.exists():
        return changes
    
    cutoff = datetime.now().timestamp() - (days * 86400)
    
    for item in wiki_path.glob('*.md'):
        stat = item.stat()
        if stat.st_mtime > cutoff:
            # Get file type/category
            name = item.stem.lower()
            if name.startswith('concept_'):
                category = 'Concept'
            elif name.startswith('entity_'):
                category = 'Entity'
            elif name.startswith('src_'):
                category = 'Source'
            elif name.startswith('topic_'):
                category = 'Topic'
            else:
                category = 'Other'
            
            changes.append({
                'file': item.name,
                'modified': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M'),
                'category': category,
                'word_count': len(open(item).read().split()) if item.suffix == '.md' else 0
            })
    
    return sorted(changes, key=lambda x: x['modified'], reverse=True)

def categorize_changes(changes):
    """Categorize changes by type"""
    categories = {
        'Concepts': [],
        'Entities': [],
        'Sources': [],
        'Topics': [],
        'Other': []
    }
    
    for change in changes:
        cat = change['category']
        if cat in categories:
            categories[cat].append(change)
        else:
            categories['Other'].append(change)
    
    return categories

def generate_insights(categorized):
    """Generate insights from categorized changes"""
    insights = []
    
    if categorized['Concepts']:
        count = len(categorized['Concepts'])
        insights.append(f"Added {count} new concept notes - opportunity for knowledge distillation blog")
    
    if categorized['Entities']:
        count = len(categorized['Entities'])
        insights.append(f"Updated {count} entity profiles - useful for reference documentation")
    
    if categorized['Sources']:
        count = len(categorized['Sources'])
        insights.append(f"Modified {count} source notes - review for synthesis opportunities")
    
    if summarized := sum(len(v) for v in categorized.values()):
        insights.append(f"Total wiki activity: {summarized} changes")
    
    return insights

def generate_weekly_digest():
    week_start, timestamp = get_week_start()
    
    wiki_dir = '/home/parth/projects/SecondBrain/wiki'
    changes = scan_recent_wiki_changes(wiki_dir, days=7)
    categorized = categorize_changes(changes)
    insights = generate_insights(categorized)
    
    digest = {
        'week_of': week_start,
        'generated_at': timestamp,
        'summary': {
            'total_changes': len(changes),
            'categories': {
                'concepts': len(categorized['Concepts']),
                'entities': len(categorized['Entities']),
                'sources': len(categorized['Sources']),
                'topics': len(categorized['Topics'])
            }
        },
        'recent_changes': changes[:20],
        'categorized': categorized,
        'insights': insights,
        'recommendations': [
            'Review new concepts for blog post ideas',
            'Synthesize related entity/term pairs',
            'Check if any changes warrant social media sharing'
        ]
    }
    
    return digest

def main():
    try:
        digest = generate_weekly_digest()
        
        print(f"Wiki Weekly Digest - Week of {digest['week_of']}")
        print(f"Generated: {digest['generated_at']}")
        print(f"Total changes: {digest['summary']['total_changes']}")
        print()
        
        print("Insights:")
        for insight in digest['insights']:
            print(f"  • {insight}")
        print()
        
        print("Recent Changes:")
        for change in digest['recent_changes'][:5]:
            print(f"  [{change['modified']}] {change['file']} ({change['category']})")
        
        # Save digest
        output_path = Path(f"/home/parth/projects/cron-system/static/wiki-digest/{digest['week_of']}-digest.json")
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