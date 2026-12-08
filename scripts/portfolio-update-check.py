#!/usr/bin/env python
"""
Portfolio Update Check
Checks GitHub activity and updates portfolio metrics weekly Monday 9:00 AM IST.
"""
import os
import sys
import json
from datetime import datetime, timedelta
from pathlib import Path

def fetch_repo_metrics(repo_path):
    """Fetch metrics from a Git repository"""
    try:
        # Get latest commit info
        import subprocess
        
        result = subprocess.run(
            ['git', 'log', '-1', '--format=%H|%an|%ad|%s'],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode == 0:
            parts = result.stdout.strip().split('|')
            if len(parts) >= 4:
                return {
                    'commit_hash': parts[0],
                    'author': parts[1],
                    'date': parts[2],
                    'message': parts[3]
                }
    except Exception:
        pass
    
    return {'error': 'Could not fetch commit info'}

def count_projects_by_type(repo_path):
    """Count projects by type based on structure"""
    counts = {
        'python': 0,
        'typescript': 0,
        'react': 0,
        'other': 0
    }
    
    if not repo_path.exists():
        return counts
    
    for item in repo_path.iterdir():
        if item.is_dir():
            files = list(item.glob('*.py'))
            if files:
                counts['python'] += 1
            else:
                counts['other'] += 1
    
    return counts

def generate_portfolio_report():
    """Generate portfolio update report"""
    today = datetime.now().strftime('%Y-%m-%d')
    
    # Check AI-OS repo
    ai_os_path = Path('/home/parth/projects/AI-OS')
    ai_os_commit = fetch_repo_metrics(ai_os_path) if ai_os_path.exists() else {'error': 'Not found'}
    
    # Check cron-system repo
    cron_path = Path('/home/parth/projects/cron-system')
    cron_commit = fetch_repo_metrics(cron_path) if cron_path.exists() else {'error': 'Not found'}
    
    # Check SecondBrain repo
    sb_path = Path('/home/parth/projects/SecondBrain')
    sb_commit = fetch_repo_metrics(sb_path) if sb_path.exists() else {'error': 'Not found'}
    
    report = {
        'generated_at': f"{today} 09:00 IST",
        'repos': {
            'AI-OS': {
                'path': str(ai_os_path),
                'last_commit': ai_os_commit
            },
            'cron-system': {
                'path': str(cron_path),
                'last_commit': cron_commit
            },
            'SecondBrain': {
                'path': str(sb_path),
                'last_commit': sb_commit
            }
        },
        'metrics': {
            'ai_os_projects': count_projects_by_type(ai_os_path),
            'total_skills': len(list(ai_os_path.glob('.claude/skills/*'))) if ai_os_path.exists() else 0
        }
    }
    
    return report

def main():
    try:
        report = generate_portfolio_report()
        
        print(f"Portfolio Update Check - {report['generated_at']}")
        print()
        
        for repo, data in report['repos'].items():
            print(f"{repo}:")
            if 'last_commit' in data and 'commit_hash' in data['last_commit']:
                c = data['last_commit']
                print(f"  Latest: {c['message'][:50]}...")
                print(f"  Author: {c['author']} | {c['date']}")
            else:
                print(f"  Status: {data['last_commit'].get('error', 'Unknown')}")
            print()
        
        # Save report
        output_path = Path(f"/home/parth/projects/cron-system/static/portfolio-updates/{report['generated_at'].split()[0]}.json")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"Report saved to {output_path}")
        return 0
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())