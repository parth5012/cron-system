#!/usr/bin/env python3
"""
freelance_direct_fetcher.py
===========================

Fetches recent project postings directly from freelance platforms
(Truelancer via __NEXT_DATA__, PeoplePerHour RSS, Internshala scraping),
scores them against Parth's relevance profile (references/freelance-filter.md),
posts relevant ones to Slack, and caches processed URLs.

Updated to fix broken Freelancer.com RSS and use direct Truelancer scraping.
"""

import os
import sys
import json
import time
import argparse
import urllib.request
import urllib.error
import urllib.parse
import re
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).resolve().parent
ROOT_DIR = SCRIPT_DIR.parent
CACHE_PATH = SCRIPT_DIR / ".freelance_digest_cache.json"
FILTER_PATH = ROOT_DIR / "references" / "freelance-filter.md"

# ---------------------------------------------------------------------------
# Env Helper
# ---------------------------------------------------------------------------
def get_env_var(var_name):
    val = os.getenv(var_name)
    if val:
        return val
    # Fallback to local .env
    env_path = ROOT_DIR / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith(f"{var_name}="):
                parts = line.strip().split("=", 1)
                if len(parts) == 2:
                    v = parts[1].strip()
                    if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
                        v = v[1:-1]
                    return v
    return None

# ---------------------------------------------------------------------------
# Filter Loader
# ---------------------------------------------------------------------------
def _add_keywords(target_set, text):
    text = text.strip()
    if text.startswith("-"):
        text = text[1:]
    parts = text.replace("\n", ",").split(",")
    for part in parts:
        kw = part.strip().strip('"').strip("'").lower()
        if kw.startswith("-"):
            kw = kw[1:].strip()
        if kw and kw not in ("each",):
            target_set.add(kw)

def load_filter():
    strong, soft, exclude, threshold, gig_signals = (set(), set(), set(), 3, set())
    current = None
    
    if FILTER_PATH.exists():
        raw = FILTER_PATH.read_text(encoding="utf-8").splitlines()
        
        for line in raw:
            line_strip = line.strip()
            low = line_strip.lower()
            
            # Check for ### section headings first (explicit match)
            if line_strip.startswith("### strong_keywords"):
                rest = line.split(":", 1)[1] if ":" in line else ""
                if rest.strip():
                    _add_keywords(strong, rest)
                current = "strong"
                continue
            elif line_strip.startswith("### soft_keywords"):
                rest = line.split(":", 1)[1] if ":" in line else ""
                if rest.strip():
                    _add_keywords(soft, rest)
                current = "soft"
                continue
            elif line_strip.startswith("### exclude_keywords"):
                rest = line.split(":", 1)[1] if ":" in line else ""
                if rest.strip():
                    _add_keywords(exclude, rest)
                current = "exclude"
                continue
            elif line_strip.startswith("### downweight_keywords") or line_strip.startswith("### downweight_keywords  "):
                # downweight keywords handled via continuation lines
                current = None
                continue
            elif line_strip.startswith("### threshold"):
                try:
                    threshold = int(line.split("=")[1].strip())
                except Exception:
                    pass
                current = None
                continue
            elif line_strip.startswith("### gig signal") or line_strip.startswith("### gig signals"):
                rest = line.split(":", 1)[1] if ":" in line else ""
                if rest.strip():
                    _add_keywords(gig_signals, rest)
                current = "gig"
                continue
            
            # Reset section on plain comment line (single #), not ### section headings
            if line_strip.startswith("#") and not line_strip.startswith("###"):
                current = None
                continue
            
            if not line_strip:
                continue
                
            # Continuation lines: bullet lists belong to current section
            if current and line_strip.startswith("- "):
                _add_keywords(
                    strong if current == "strong" else
                    soft if current == "soft" else
                    exclude, line_strip
                )
                    
    return strong, soft, exclude, threshold, gig_signals

# ---------------------------------------------------------------------------
# Scoring Logic
# ---------------------------------------------------------------------------
def score_project(proj, strong, soft, exclude):
    text = f"{proj.get('title', '')}\n{proj.get('skills', '')}\n{proj.get('description', '')}".lower()
    score = 0
    matched = []
    
    for kw in strong:
        if kw in text:
            score += 3
            matched.append(kw)
    for kw in soft:
        if kw in text:
            score += 1
            matched.append(kw)
    for kw in exclude:
        if kw in text:
            score -= 5
            matched.append(f"EXCLUDE:{kw}")
            
    return score, matched

# ---------------------------------------------------------------------------
# HTML Cleaning
# ---------------------------------------------------------------------------
def clean_html(text):
    if not text:
        return ""
    text = re.sub(r'<[^>]+>', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

# ---------------------------------------------------------------------------
# Crawling / Fetching
# ---------------------------------------------------------------------------

def fetch_rss_feed(url):
    """Fetches and parses an RSS feed URL, returning a list of job dicts."""
    print(f"Fetching RSS feed from: {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = resp.read()
    except Exception as e:
        print(f"Error fetching RSS {url}: {e}")
        return []
    
    # Try parsing XML. If it fails due to malformed XML, fall back to regex.
    try:
        import xml.etree.ElementTree as ET
        root = ET.fromstring(data)
        items = []
        for item in root.findall(".//item"):
            title = item.find("title")
            link = item.find("link")
            desc = item.find("description")
            items.append({
                "title": title.text if title is not None else "",
                "url": link.text if link is not None else "",
                "description": clean_html(desc.text) if desc is not None else "",
                "skills": "",
                "budget": "N/A"
            })
        return items
    except Exception:
        # Regex fallback for RSS parsing
        items = []
        # Convert bytes to string
        text = data.decode("utf-8", errors="ignore")
        item_blocks = re.findall(r'<item>(.*?)</item>', text, re.DOTALL)
        for block in item_blocks:
            title_m = re.search(r'<title>(.*?)</title>', block, re.DOTALL)
            link_m = re.search(r'<link>(.*?)</link>', block, re.DOTALL)
            desc_m = re.search(r'<description>(.*?)</description>', block, re.DOTALL)
            
            title = title_m.group(1).strip() if title_m else ""
            link = link_m.group(1).strip() if link_m else ""
            desc = desc_m.group(1).strip() if desc_m else ""
            
            # Strip CDATA if present
            if title.startswith("<![CDATA["):
                title = title[9:-3]
            if link.startswith("<![CDATA["):
                link = link[9:-3]
            if desc.startswith("<![CDATA["):
                desc = desc[9:-3]
                
            items.append({
                "title": title,
                "url": link,
                "description": clean_html(desc),
                "skills": "",
                "budget": "N/A"
            })
        return items


def _requires_membership(p):
    """Check if a Truelancer project requires Basic/higher membership to bid."""
    if p.get("platform", "marketplace") != "marketplace":
        return True
    if p.get("isEnterpriseJob", False):
        return True
    if p.get("addon_private", 0) != 0:
        return True
    return False


def fetch_truelancer_directly(queries):
    """
    Simple direct scraper that gets recent Truelancer jobs by querying the search page
    and parsing the __NEXT_DATA__ hydration JSON. Bypasses RSS and Apify.
    Skips projects that require Basic/higher membership plan for bidding.
    """
    items = []
    seen_urls = set()
    skipped_membership = 0
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5"
    }

    for query in queries:
        quoted_query = urllib.parse.quote(query)
        url = f"https://www.truelancer.com/freelance-jobs?q={quoted_query}"
        print(f"Scraping Truelancer directly for query: '{query}'")
        
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=20) as response:
                html = response.read().decode("utf-8", errors="ignore")
            
            # Find Next.js hydration data
            match = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', html)
            if not match:
                print(f"  No __NEXT_DATA__ script found for Truelancer query '{query}'.")
                continue
                
            data = json.loads(match.group(1))
            projects_dict = data.get("props", {}).get("pageProps", {}).get("data", {}).get("projects", {})
            project_list = projects_dict.get("data", [])
            
            retrieved_count = 0
            for p in project_list:
                title = p.get("title", "")
                link = p.get("link", "")

                if not title or not link:
                    continue

                if link in seen_urls:
                    continue
                seen_urls.add(link)

                if _requires_membership(p):
                    skipped_membership += 1
                    continue
                
                # Skills extraction
                skills_list = p.get("skills", [])
                skills_val = ", ".join([s.get("tagName", s.get("name", "")) for s in skills_list if isinstance(s, dict)])
                
                # Budget formatting
                job_type = p.get("jobTypeName", "") or p.get("displayjobtype", {}).get("displayvalue", "")
                budget_amt = p.get("budget", "")
                currency = p.get("currency", "")
                curr_symbol = "$" if currency == "USD" else (currency if currency else "")
                
                if "hourly" in job_type.lower():
                    budget = f"Hourly: {curr_symbol}{budget_amt}" if budget_amt else "Hourly: open"
                else:
                    budget = f"Fixed: {curr_symbol}{budget_amt}" if budget_amt else "Fixed: open"
                    
                items.append({
                    "title": title,
                    "url": link,
                    "description": clean_html(p.get("description", "")),
                    "skills": skills_val,
                    "budget": budget
                })
                retrieved_count += 1
                
            print(f"  Retrieved {retrieved_count} unique items for query '{query}' (skipped {skipped_membership} membership-gated)")
            # Be gentle on Truelancer's servers
            time.sleep(1.5)
            
        except Exception as e:
            print(f"  Error scraping Truelancer for query '{query}': {e}")
            
    return items

# ---------------------------------------------------------------------------
# PeoplePerHour RSS Fetcher
# ---------------------------------------------------------------------------
def fetch_peopleperhour_rss(keywords):
    """Fetch jobs from PeoplePerHour RSS feeds with deduplication at fetch level."""
    all_items = []
    seen_urls = set()  # Deduplication at fetch level
    
    for kw in keywords:
        # PeoplePerHour RSS format
        url = f"https://www.peopleperhour.com/feed/jobs?keyword={urllib.parse.quote(kw)}"
        print(f"Fetching PeoplePerHour RSS for keyword: '{kw}'")
        
        Listings = fetch_rss_feed(url)
        for listing in Listings:
            url = listing.get("url", "")
            if not url:
                continue
            
            # Fetch-level deduplication: skip if we've already seen this URL
            if url in seen_urls:
                continue
            seen_urls.add(url)
            
            listing["platform"] = "PeoplePerHour"
            listing["title"] = f"[PeoplePerHour] {listing['title']}"
            listing["budget"] = listing.get("budget", "N/A")
            all_items.append(listing)
    
    return all_items

# ---------------------------------------------------------------------------
# Internshala Scraper
# ---------------------------------------------------------------------------
def scrape_internshala(keywords):
    """Scrapes Internshala for relevant internships."""
    jobs = []
    seen_ids = set()
    
    for kw in keywords:
        url = f"https://internshala.com/internships/keywords-{kw}/"
        print(f"Scraping Internshala for '{kw}': {url}")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                html = resp.read().decode("utf-8", errors="ignore")
        except Exception as e:
            print(f"Error scraping Internshala for {kw}: {e}")
            continue
            
        pattern = r'(id="individual_internship_(\d+)".*?)(?=id="individual_internship_|\Z)'
        blocks = re.findall(pattern, html, re.DOTALL)
        
        for block_html, inst_id in blocks:
            if inst_id in seen_ids:
                continue
            seen_ids.add(inst_id)
            
            # Title
            title_m = re.search(r'class="job-title-href"[^>]*>(.*?)</a>', block_html)
            title = title_m.group(1).strip() if title_m else "Unknown Title"
            
            # Link
            link_m = re.search(r'href="(/internship/detail/[^"]+)"', block_html)
            link = "https://internshala.com" + link_m.group(1) if link_m else "Unknown Link"
            
            # Company
            company_m = re.search(r'class="company-name"[^>]*>\s*(.*?)\s*</p>', block_html)
            if not company_m:
                company_m = re.search(r'class="company-name"[^>]*>\s*class="company_name_link"[^>]*>(.*?)</a>', block_html, re.DOTALL)
            company = company_m.group(1).strip() if company_m else "Unknown Company"
            company = clean_html(company)
            
            # Location
            loc_match = re.search(r'class="row-1-item locations"[^>]*>(.*?)</div>', block_html, re.DOTALL)
            location = clean_html(loc_match.group(1)) if loc_match else "Unknown"
            
            # Stipend
            stipend_match = re.search(r'class=[\'"]stipend[\'][^>]*(.*?)</span>', block_html)
            stipend = stipend_match.group(1).strip() if stipend_match else "N/A"
            
            # Build full text for description and skill checks
            full_text = clean_html(block_html)
            
            # Extract skills from bottom of block (class="tags_container" or tags list)
            skills = ""
            skills_m = re.findall(r'<span class="round_tabs">\s*(.*?)\s*</span>', block_html)
            if skills_m:
                skills = ", ".join([clean_html(s) for s in skills_m])
                
            jobs.extend([
                {
                    "title": f"[Internshala] {title}",
                    "company": company,
                    "location": location,
                    "budget": stipend,
                    "skills": skills,
                    "description": full_text,
                    "url": link,
                    "platform": "Internshala"
                }
            ])
            
    return jobs

# ---------------------------------------------------------------------------
# Slack Integration
# ---------------------------------------------------------------------------
def post_to_slack(bot_token, job, score, matched):
    """Post single job to Slack as a nice message."""
    title = job.get("title", "Untitled")
    url = job.get("url", "")
    budget = job.get("budget", "N/A")
    skills = job.get("skills", "")
    description = job.get("description", "")
    platform = job.get("platform", "Freelance Platform")
    
    text = f"*{title}*\n"
    if budget:
        text += f"> *Budget:* {budget}\n"
    if skills:
        text += f"> *Skills:* {skills}\n"
    if description:
        text += f"\n{description[:150]}...\n"
    text += f"\n<{url}|View on {platform}>"
    text += f"\n\n> Relevance Score: {score} | Keywords: {', '.join(matched[:5])}"
    
    payload = {
        "channel": "C0CFJTEFWUR",
        "text": text
    }
    
    headers = {
        "Authorization": f"Bearer {bot_token}",
        "Content-Type": "application/json",
    }
    req = urllib.request.Request(
        "https://slack.com/api/chat.postMessage",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST"
    )
    
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            result = json.loads(resp.read().decode("utf-8"))
            return result.get("ok", False)
    except Exception as e:
        print(f"Slack post error: {e}")
        return False

# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------
def load_cache():
    if CACHE_PATH.exists():
        try:
            return json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"processed": [], "processed_urls": []}

def save_cache(cache):
    CACHE_PATH.write_text(json.dumps(cache, indent=2), encoding="utf-8")

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    if hasattr(sys.stdout, 'reconfigure'):
        try:
            sys.stdout.reconfigure(encoding='utf-8')
        except Exception:
            pass
    
    ap = argparse.ArgumentParser(description="Direct Freelance Platforms Scraper & Fetcher")
    ap.add_argument("--post", action="store_true", help="Actually post to Slack. Default dry-run.")
    ap.add_argument("--reset-cache", action="store_true", help="Clear cache of processed URLs.")
    ap.add_argument("--threshold", type=int, default=None,
                    help="Override relevance threshold from filter file.")
    args = ap.parse_args()
    
    if args.reset_cache:
        if CACHE_PATH.exists():
            CACHE_PATH.unlink()
            print("Cache cleared.")
            
    strong, soft, exclude, threshold, gig_signals = load_filter()
    
    # Allow threshold override from CLI
    if args.threshold is not None:
        threshold = args.threshold
    
    # Get bot token early if in post mode
    bot_token = None
    if args.post:
        bot_token = get_env_var("SLACK_BOT_TOKEN")
        if not bot_token:
            print("ERROR: --post mode requires SLACK_BOT_TOKEN in environment or .env file.")
            sys.exit(1)
    
    print(f"[{'POST MODE' if args.post else 'DRY RUN'}] threshold={threshold}")
    
    cache = load_cache()
    processed_urls = set(cache.get("processed_urls", []))
    
    jobs = []
    
    # 1. Fetch PeoplePerHour RSS (with fetch-level deduplication)
    peopleperhour_kws = ["python", "fastapi", "django", "machine-learning", "llm", "ai-agent"]
    pph_jobs = fetch_peopleperhour_rss(peopleperhour_kws)
    for job in pph_jobs:
        job["platform"] = "PeoplePerHour"
        jobs.append(job)
    
    # 2. Fetch Truelancer directly via __NEXT_DATA__
    truelancer_kws = ["python", "fastapi", "django", "machine-learning", "llm", "ai-agent", "automation"]
    truelancer_jobs = fetch_truelancer_directly(truelancer_kws)
    for job in truelancer_jobs:
        job["platform"] = "Truelancer"
        job["title"] = f"[Truelancer] {job['title']}"
        jobs.append(job)
    
    # 3. Scrape Internshala
    internshala_kws = ["python", "machine-learning", "fastapi", "django", "react", "nextjs"]
    internshala_jobs = scrape_internshala(internshala_kws)
    jobs.extend(internshala_jobs)
    
    print(f"\nFetched {len(jobs)} total jobs from platforms.")
    
    posted = 0
    skipped_seen = 0
    skipped_low_score = 0
    
    for job in jobs:
        url = job.get("url", "")
        if not url:
            continue
        if url in processed_urls:
            skipped_seen += 1
            continue
            
        score, matched = score_project(job, strong, soft, exclude)
        
        if score >= threshold:
            print(f"Match [{score}]: {job['title']} (URL: {url})")
            if args.post:
                success = post_to_slack(bot_token, job, score, matched)
                if success:
                    posted += 1
                    processed_urls.add(url)
            else:
                print(f"  Dry-run match. Keywords matched: {matched}")
                posted += 1
        else:
            skipped_low_score += 1
            
    # Save cache
    if args.post:
        cache["processed_urls"] = list(processed_urls)
        save_cache(cache)
        
    print(f"\nDone direct fetch. posted/matched={posted} skipped_seen={skipped_seen} skipped_low_score={skipped_low_score}")

if __name__ == "__main__":
    main()