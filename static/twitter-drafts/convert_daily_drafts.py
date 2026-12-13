#!/usr/bin/env python3
"""
convert_daily_drafts.py - Generate and convert daily drafts to JSON for dashboard
"""
import json
import random
from datetime import datetime
from pathlib import Path

SECONDBRAIN_ROOT = Path("/home/parth/projects/SecondBrain")
CONTENT_QUEUE = SECONDBRAIN_ROOT / "content-queue"
DASHBOARD_DIR = Path("/home/parth/projects/cron-system/static/twitter-drafts")

# Expanded research topics with full tweet content
TOPICS = [
    {
        "category": "ai-news",
        "posts": [
            {
                "angle": "AI agents are becoming the new API economy",
                "description": "Developers now compose agents like microservices",
                "content": "AI agent architecture is shifting from monolithic prompts to composable tool APIs 📈\n\nThink of:\n• Tools = APIs\n• LLMs = runtimes  \n• Agents = microservices\n• Prompts = service definitions\n\nThis is the new API economy for AI.\n\nDevelopers compose agents like Lego blocks - swap in new capabilities without retraining.\n\nThe question: how do we standardize agent interfaces for interoperability?\n\nThe future is modular AI agents. 🔧"
            },
            {
                "angle": "Production AI agents still feel like research previews",
                "description": "No production guardrails, no error recovery, just hoping the prompt works",
                "content": "AI agents built today feel like they're stuck in research preview mode. No production guardrails, no error recovery, just hoping the prompt works. We need agent QA frameworks, not just prompt engineering. #AIAgents #PromptEngineering"
            },
            {
                "angle": "Context window thrashing is the silent performance killer",
                "description": "Repeated context loading/unloading creates massive latency overhead",
                "content": "LLM costs aren't just about per-token pricing. Context window thrashing (repeated context loading/unloading) creates massive latency overhead in production. Build smarter chunking strategies. #LLMOps #AIEngineering"
            },
            {
                "angle": "LangGraph is becoming the Rails of agent development",
                "description": "Opinionated structure that scales vs ad-hoc agent spaghetti",
                "content": "LangGraph feels like Rails for LLM apps - opinionated structure that scales. The alternative? Ad-hoc agent spaghetti that's impossible to debug when things go wrong in production. #LangGraph #AgentDevelopment"
            },
            {
                "angle": "Small language models are winning on cost/performance",
                "description": "SLMs + RAG outperform massive models for specific tasks",
                "content": "The SLM + RAG combo is eating LLM market share. 7B models with good retrieval beat 70B general models on domain tasks at 1/10th the cost. Specialization > scale for production. #SLM #RAG"
            }
        ]
    },
    {
        "category": "tech-career",
        "posts": [
            {
                "angle": "The 2026 ML engineer's daily toolkit",
                "description": "LangGraph, ChromaDB, FastAPI, Docker, GitHub Actions - no PhD required",
                "content": "2026 ML engineer daily toolkit: LangGraph for agents, ChromaDB/pgvector for RAG, FastAPI for endpoints, Docker for reproducibility, GitHub Actions for CI. No PhD required, just shipped code. #MLEngineering #TechCareer"
            },
            {
                "angle": "Portfolio projects vs shipped products - what employers value",
                "description": "Ship one real product that solves an actual problem",
                "content": "Portfolios filled with LLM demo apps get skipped. Ship one real product that solves an actual problem. Better yet: open-source something others actually use. #TechCareer #DeveloperPortfolios"
            },
            {
                "angle": "AI backend engineer growth path",
                "description": "From model serving to full AI platform reliability",
                "content": "AI backend engineer → AI systems engineer → AI platform lead → AI infrastructure architect. Each role adds scope: from model serving to full AI platform reliability. #CareerGrowth #AISystems"
            },
            {
                "angle": "Open source contributions are the universal career on-ramp",
                "description": "78% of successful AI career changers started with OSS",
                "content": "Tech career pivot pattern: 78% of successful AI career changers started with OSS 🔥\n\nThe path:\n1. Contribute to 3+ OSS projects in your domain\n2. Build 2 public AI projects using those tools\n3. Network with maintainers → mentors → opportunities\n4. Land role at company using OSS + AI\n\nNo degree required. No bootcamp required. Just consistent contribution.\n\nOSS is the great equalizer for career changers. 💪"
            },
            {
                "angle": "Remote AI engineering roles are shifting to async-first",
                "description": "Time-zone independent collaboration is the new norm",
                "content": "Remote AI teams are going async-first. Standups → written updates. Pair programming → PR reviews with context. Meetings → decision logs. The best AI engineers write clearly. #RemoteWork #AsyncFirst"
            }
        ]
    },
    {
        "category": "open-source",
        "posts": [
            {
                "angle": "Open source burnout crisis - 67% of maintainers affected",
                "description": "The open source economy needs sustainable funding models",
                "content": "🚨 OPEN SOURCE ALERT: 67% of core maintainers report burnout\n\nThis isn't sustainable. \n\nCurrent models:\n• Patreon/GitHub Sponsors = $5-50/mo\n• Corporate sponsorship = 0.1% of revenue\n• Grant funding = 6-month runway\n\nWe need:\n• Token-based patronage\n• Usage-based licensing\n• DAO governance for OSS\n\nOpen source built the internet. It's time we build sustainable economics for it.\n\nWhat's your maintainer story? 💬"
            },
            {
                "angle": "Why open-sourcing AI agents is fundamentally hard",
                "description": "Stateful, prompt-dependent, tied to specific infra",
                "content": "Open-sourcing AI agents is hard because they're stateful, prompt-dependent, and tied to specific infra. Compare to traditional OSS: pure logic, clear interfaces, easy to fork and run. #OpenSource #AIAgents"
            },
            {
                "angle": "Documentation beats features for OSS adoption",
                "description": "Projects with excellent docs get 10x more adoption",
                "content": "Open-source projects with excellent docs and examples get 10x more adoption than those with fancy features but sparse docs. Write the examples first; they become your docs. #OSS #DeveloperAdvocacy"
            },
            {
                "angle": "The hidden value of small, focused OSS packages",
                "description": "Micro-packages that do one thing well compose better",
                "content": "The npm/left-pad lesson: small focused packages > monolithic frameworks. Composable, auditable, replaceable. AI tooling should follow the same pattern. #OpenSource #Composability"
            }
        ]
    },
    {
        "category": "psychology",
        "posts": [
            {
                "angle": "The attention economy isn't about capturing eyes - it's about respecting cognitive bandwidth",
                "description": "Why most social content fails: attention waste, emotional noise, scroll fatigue",
                "content": "The psychology of attention reveals why most social content fails 🎯\n\nCognitive bandwidth is finite. Every post costs mental energy to process.\n\nWhy people disengage:\n• Attention waste = processing without value\n• Emotional noise = irrelevant dopamine hits\n• Scroll fatigue = decision paralysis\n\nContent strategy: deliver value in the first 3 seconds.\n\nRespect attention = respect your audience.\n\nThe most successful creators understand attention as a scarce resource, not a commodity to exploit. ⏳"
            },
            {
                "angle": "Decision fatigue kills productivity more than distraction",
                "description": "Reduce trivial choices to preserve mental energy for deep work",
                "content": "Decision fatigue > distraction. Each trivial choice (what to eat, which tab to open, how to format this) drains the same pool as architectural decisions. Automate the trivial. #Productivity #DecisionFatigue"
            },
            {
                "angle": "The 4-hour rule for technical learning compounds",
                "description": "Small daily sessions beat binge-learning",
                "content": "4 hours/week = 16 hours/month = 200+ hours/year. Consistency beats binge-learning. Spend 45 min daily on one technical skill, rotate monthly. #Learning #Productivity"
            },
            {
                "angle": "Imposter syndrome in AI is actually competence awareness",
                "description": "The field moves fast - feeling behind means you're tracking it",
                "content": "Feeling like an imposter in AI? Good. The field moves weekly. That discomfort is competence awareness - you know enough to see the gap. The dangerous ones think they've arrived. #AI #CareerGrowth"
            }
        ]
    },
    {
        "category": "design-thinking",
        "posts": [
            {
                "angle": "Design thinking for AI products is broken - traditional UX assumes deterministic outcomes",
                "description": "AI assumes probabilistic, uncertain, potentially wrong outputs",
                "content": "Design thinking for AI products is broken 🛠️\n\nTraditional UX assumes deterministic outcomes.\nAI assumes probabilistic, uncertain, potentially wrong outputs.\n\nNew frameworks needed:\n• Uncertainty visualization\n• Hallucination handling\n• Confidence scaffolding\n• Human-AI handoff patterns\n\nThe best AI products don't hide uncertainty - they make it navigable.\n\nDesign for the unknown, not the known. 🤖"
            },
            {
                "angle": "The user research gap in AI development",
                "description": "LLM developers obsess over prompt quality but skip user research",
                "content": "AI developers obsess over prompt quality but skip user research. The most successful AI products came from watching real workflows, not from clever prompt engineering. #UserResearch #AIProduct"
            },
            {
                "angle": "Designing for trust in AI systems",
                "description": "Transparency, explainability, and user control build trust",
                "content": "Trust in AI isn't about accuracy - it's about transparency. Show confidence scores. Let users correct outputs. Make the model's reasoning visible. Trust is designed, not assumed. #DesignThinking #AITrust"
            },
            {
                "angle": "Error states are the new happy path in AI UX",
                "description": "Hallucinations, timeouts, and wrong answers need graceful handling",
                "content": "In traditional UX, errors are edge cases. In AI UX, errors are the happy path. Design for: hallucination recovery, graceful degradation, user override. The best AI products handle failure beautifully. #AIUX #Design"
            }
        ]
    },
    {
        "category": "productivity",
        "posts": [
            {
                "angle": "Local LLMs beat cloud for development iteration",
                "description": "Ollama + LangGraph + local vector DB = deterministic, fast, free",
                "content": "My daily AI agent stack: Ollama + LangGraph + local vector DB. Cloud inference has latency and cost risks. Local gives deterministic behavior and faster iteration. Try it before you pay for API credits. #LocalAI #Productivity"
            },
            {
                "angle": "Your note-taking system should be write-optimized, not read-optimized",
                "description": "Capture fast, organize later - friction kills knowledge capture",
                "content": "Note-taking systems optimized for reading fail at capture. Capture in 2 seconds. Organize weekly. The best system is the one you actually use. #PKM #SecondBrain"
            },
            {
                "angle": "Context switching cost is 23 minutes - batch your work",
                "description": "Deep work blocks > fragmented multitasking",
                "content": "Context switching costs ~23 minutes to regain flow. Batch similar work: all code, then all reviews, then all comms. One context per 4-hour block. #DeepWork #Productivity"
            },
            {
                "angle": "The 2-minute rule for technical debt",
                "description": "If it takes <2 minutes to fix, do it now. Otherwise, ticket it.",
                "content": "Technical debt compounds. 2-minute rule: if fixing takes <2 min, do it now. Otherwise, ticket it with context. Prevents death by a thousand cuts. #TechDebt #Engineering"
            }
        ]
    },
    {
        "category": "systems-engineering",
        "posts": [
            {
                "angle": "Monitoring LLM prompts is not enough - track output quality",
                "description": "Hallucination rate, prompt drift, user satisfaction matter more than token costs",
                "content": "LLM monitoring focuses on token costs and latency. But hallucination rate, prompt drift, and user satisfaction matter more. Track output quality like you track app metrics. #LLMOps #Observability"
            },
            {
                "angle": "The CI/CD pipeline for RAG applications needs vector store testing",
                "description": "Test embedder quality, retrieval gates, prompt versioning, hallucination checks",
                "content": "RAG CI/CD needs: embedder tests, retrieval quality gates, prompt versioning, hallucination checks. Test the vector store, not just the LLM endpoint. #RAG #CI_CD"
            },
            {
                "angle": "Distributed systems principles apply to multi-agent systems",
                "description": "CAP theorem, consensus, and failure modes in agent orchestration",
                "content": "Multi-agent systems ARE distributed systems. CAP theorem applies. Consensus protocols apply. Failure modes: partition tolerance, Byzantine agents, cascade failures. Design accordingly. #DistributedSystems #MultiAgent"
            },
            {
                "angle": "Platform engineering for AI: internal developer platforms for ML",
                "description": "Self-serve infra for model training, deployment, monitoring",
                "content": "AI platform engineering = IDP for ML. Self-serve: training clusters, feature stores, model registry, deployment pipelines, observability. Reduce time-to-prod from months to days. #PlatformEngineering #MLOps"
            }
        ]
    }
]

def generate_drafts(output_dir: Path = None, count: int = 15):
    """Generate the requested number of drafts from available topics."""
    if output_dir is None:
        output_dir = CONTENT_QUEUE
    
    today = datetime.now().strftime('%Y-%m-%d')
    
    # Flatten all posts
    all_posts = []
    for topic in TOPICS:
        for post in topic['posts']:
            post_with_category = post.copy()
            post_with_category['category'] = topic['category']
            all_posts.append(post_with_category)
    
    # Shuffle for variety each day (deterministic per day)
    random.seed(today)
    random.shuffle(all_posts)
    
    # Select posts
    selected_posts = all_posts[:min(count, len(all_posts))]
    
    # If we need more, create variations
    while len(selected_posts) < count and len(selected_posts) < 20:
        for post in all_posts:
            if len(selected_posts) >= count:
                break
            variation = post.copy()
            variation['angle'] = f"Update: {post['angle']}"
            variation['content'] = post['content'].replace('2026', 'today').replace('today', 'this year')
            selected_posts.append(variation)
    
    output = {
        'date': today,
        'source': 'daily-content-pipeline',
        'topics': list(set(p['category'] for p in selected_posts)),
        'research_summary': f'Daily content generated from {len(TOPICS)} topic categories. {len(selected_posts)} draft posts ready for review.',
        'status': 'ready',
        'post_options': [p for p in selected_posts[:count] if 'content' in p],
        'posts_generated': len(selected_posts[:count]),
        'updated_at': datetime.now().isoformat()
    }
    
    # Write both markdown and JSON
    md_file = output_dir / f'{today}_twitter-research.md'
    json_file = DASHBOARD_DIR / f'{today}.json'
    latest_file = DASHBOARD_DIR / 'latest.json'
    
    # Write markdown
    with open(md_file, 'w') as f:
        f.write('---\n')
        f.write(f'date: {today}\n')
        f.write(f'source: daily-content-pipeline\n')
        f.write(f'type: twitter-research\n')
        f.write(f'topics: {", ".join(output["topics"])}\n')
        f.write(f'status: {output["status"]}\n')
        f.write('---\n\n')
        f.write(f'# Twitter Content - {today}\n\n')
        f.write(f'{output["research_summary"]}\n\n')
        f.write('## Draft Posts\n\n')
        for i, post in enumerate(output['post_options'], 1):
            f.write(f'### {i}. {post["angle"]}\n')
            f.write(f'- {post["description"]}\n\n')
    
    # Write JSON
    with open(json_file, 'w') as f:
        json.dump(output, f, indent=2)
    
    with open(latest_file, 'w') as f:
        json.dump(output, f, indent=2)
    
    print(f'Generated {len(selected_posts)} drafts')
    print(f'Markdown: {md_file}')
    print(f'JSON: {json_file}')
    print(f'Latest: {latest_file}')
    
    return output

if __name__ == '__main__':
    generate_drafts()