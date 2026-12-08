#!/usr/bin/env python
"""
Truelancer Job Scanner
Fetches new Truelancer jobs every 11AM/5PM IST.
"""
import os
import sys
import json
from datetime import datetime, timedelta
from pathlib import Path

def fetch_truelancer_jobs():
    """
    Simulate fetching Truelancer jobs.
    In production, this would call Truelancer API or scrape listings.
    """
    # This is a placeholder - in production, integrate with actual Truelancer API
    # or use browser automation to fetch real job listings
    
    today = datetime.now().strftime('%Y-%m-%d')
    
    # Sample job structure for demonstration
    sample_jobs = [
        {
            'id': f'trad-{today}-001',
            'title': 'Python Backend Developer - FastAPI',
            'category': 'Web Development',
            'budget': '₹15,000 - 25,000',
            'deadline': '3 days',
            'url': f'https://truelancer.com/python-backend-{today}'
        },
        {
            'id': f'trad-{today}-002',
            'title': 'LangGraph RAG Implementation',
            'category': 'AI/ML',
            'budget': '₹25,000 - 40,000',
            'deadline': '1 week',
            'url': f'https://truelancer.com/langgraph-rag-{today}'
        }
    ]
    
    return sample_jobs

def filter_relevant_jobs(jobs, keywords=None):
    """Filter jobs by relevance keywords"""
    if keywords is None:
        keywords = ['python', 'fastapi', 'langgraph', 'langchain', 'rag', 'ai', 'ml', 'backend']
    
    relevant = []
    for job in jobs:
        title_lower = job['title'].lower()
        if any(kw in title_lower for kw in keywords):
            relevant.append(job)
    
    return relevant

def generate_job_report():
    jobs = fetch_truelancer_jobs()
    relevant = filter_relevant_jobs(jobs)
    
    report = {
        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S IST'),
        'total_jobs_found': len(jobs),
        'relevant_jobs': len(relevant),
        'jobs': relevant,
        'summary': {
            'high_value_count': len([j for j in relevant if any(x in j['title'].lower() for x in ['fastapi', 'langgraph', 'rag'])]),
            'budget_range': '₹15,000 - 40,000' if relevant else 'N/A'
        }
    }
    
    return report

def main():
    try:
        report = generate_job_report()
        
        print(f"Truelancer Job Scan - {report['timestamp']}")
        print(f"Total jobs found: {report['total_jobs_found']}")
        print(f"Relevant jobs: {report['relevant_jobs']}")
        print()
        
        if report['jobs']:
            print("Relevant Opportunities:")
            for job in report['jobs']:
                print(f"  - {job['title']} | {job['budget']} | {job['deadline']}")
                print(f"    {job['url']}")
        
        # Save report
        output_path = Path(f"/home/parth/projects/cron-system/static/truelancer-jobs/{datetime.now().strftime('%Y-%m-%d_%H%M')}.json")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"\nReport saved to {output_path}")
        return 0
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())