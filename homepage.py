"""
Homepage rendering module for Cron System.
Provides an organized, uncluttered hub separating Main Applications from Categorized Static Content and Asset Sharing.

Design: variant 01 "Linear precision" (selected from 6 generated UI variants in
.tmp/ui-variants/) with five switchable colour themes (mono / sky / emerald /
amber / light) persisted in localStorage. Prompt Library and Twitter Posts are
regular Main Pages cards (first in the grid), like every other application.
"""

import html
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROUTER_OWNED_SLUGS = {"wayfinder", "email-triage", "prompt-library", "twitter-drafts"}

MAIN_PAGES = [
    {
        "id": "prompt-library",
        "title": "Prompt Library",
        "badge": "Pinned",
        "badge_color": "sky",
        "icon": "✦",
        "url": "/prompts",
        "description": "Saved prompts, kept ready to reuse across every session.",
        "category": "app",
    },
    {
        "id": "twitter-posts",
        "title": "Twitter Posts",
        "badge": "Pinned",
        "badge_color": "purple",
        "icon": "✎",
        "url": "/twitter-drafts",
        "description": "Draft posts — review them here, then ship when they're ready.",
        "category": "app",
    },
    {
        "id": "wayfinder",
        "title": "Wayfinder",
        "badge": "Core Initiative",
        "badge_color": "sky",
        "icon": "🧭",
        "url": "/wayfinder",
        "description": "Project & execution navigator, roadmap milestones, and active initiative ticket tracking.",
        "category": "app",
    },
    {
        "id": "email-triage",
        "title": "Email Triage",
        "badge": "Inbox AI",
        "badge_color": "emerald",
        "icon": "📬",
        "url": "/email-triage",
        "description": "Himalaya CLI inbox automation with TypeSafe Jev & Clef System 1 decision models.",
        "category": "app",
    },
    {
        "id": "cron-jobs",
        "title": "Engine & Cron Jobs",
        "badge": "Background Daemon",
        "badge_color": "slate",
        "icon": "⚙️",
        "url": "/api/jobs",
        "description": "Background cron tasks, automated job schedules, execution logs, and runner status.",
        "category": "app",
    },
]

# Badge dot colour per MAIN_PAGES badge_color, mapped to theme tokens.
BADGE_DOT_VAR = {
    "sky": "var(--info)",
    "amber": "var(--warn)",
    "purple": "var(--rose)",
    "emerald": "var(--emerald)",
    "indigo": "var(--muted)",
    "slate": "var(--faint)",
}

CATEGORIES = [
    {"id": "all", "name": "All Files", "icon": "📂"},
    {"id": "reports", "name": "Decks & Reports", "icon": "📑"},
    {"id": "content", "name": "Articles & Guides", "icon": "✍️"},
    {"id": "orca", "name": "Marine & Research", "icon": "🌊"},
    {"id": "tools", "name": "Tools & Workflows", "icon": "🛠️"},
    {"id": "ui", "name": "UI & Assets", "icon": "🎨"},
    {"id": "uploads", "name": "Uploads & Shared", "icon": "📦"},
]


def categorize_slug(slug: str) -> Tuple[str, str, str]:
    slug_lower = slug.lower()
    if slug_lower.startswith("content-"):
        return ("content", "Articles & Guides", "✍️")
    elif any(k in slug_lower for k in ["deck", "harness", "arch", "report", "findings"]):
        return ("reports", "Decks & Reports", "📑")
    elif any(k in slug_lower for k in ["orca", "marine", "pfz", "ncmrwf"]):
        return ("orca", "Marine & Research", "🌊")
    elif any(k in slug_lower for k in ["polybar", "glyph", "icon", "theme"]):
        return ("ui", "UI & Assets", "🎨")
    elif any(k in slug_lower for k in ["bid", "prompter", "review", "tool"]):
        return ("tools", "Tools & Workflows", "🛠️")
    elif slug_lower == "uploads":
        return ("uploads", "Uploads & Shared", "📦")
    return ("other", "Other Hosted", "📁")


def extract_dir_meta(sub_path: Path) -> Dict[str, Any]:
    slug = sub_path.name
    files = [f for f in sub_path.rglob("*") if f.is_file()]
    total_bytes = sum(f.stat().st_size for f in files)

    size_mb = total_bytes / (1024 * 1024)
    size_kb = total_bytes / 1024
    formatted_size = (
        f"{size_mb:.2f} MB" if total_bytes > 1024 * 1024 else f"{size_kb:.2f} KB"
    )

    cat_id, cat_name, cat_icon = categorize_slug(slug)

    title = ""
    idx = sub_path / "index.html"
    if idx.exists():
        try:
            content = idx.read_text(errors="ignore")
            m = re.search(r"<title>(.*?)</title>", content, re.IGNORECASE | re.DOTALL)
            if m:
                t = html.unescape(m.group(1).strip())
                t = re.sub(
                    r"\s*([|—–-]\s*(Social Content.*|Hermes Agent.*|glyph browser.*|Draft.*)?)$",
                    "",
                    t,
                ).strip()
                title = t
        except Exception:
            pass

    if not title:
        title = slug.replace("content-", "").replace("-", " ").title()

    exts = sorted(list(set(f.suffix.lower().lstrip(".") for f in files if f.suffix)))[:3]
    exts_str = " • ".join(e.upper() for e in exts) if exts else "FILES"
    newest_mtime = max((f.stat().st_mtime for f in files), default=0)

    return {
        "slug": slug,
        "title": title,
        "category_id": cat_id,
        "category_name": cat_name,
        "category_icon": cat_icon,
        "file_count": len(files),
        "total_bytes": total_bytes,
        "total_size": formatted_size,
        "exts": exts_str,
        "url": f"/{slug}",
        "newest_mtime": newest_mtime,
    }


# ---------------------------------------------------------------------------
# Styles — variant 01 "Linear precision" tokens × 5 themes.
# Default (no data-theme / sky): deep slate + sky accent. Set
# <html data-theme="mono|sky|emerald|amber|light"> to switch; the inline
# script in <head> applies the saved choice before first paint.
# ---------------------------------------------------------------------------
CSS = r"""
:root,[data-theme="sky"]{
  color-scheme:dark;
  --bg:#0a1120; --surface:#101a2e; --surface-2:#16233c; --surface-3:#1d2f4f;
  --border:rgba(148,197,255,.14); --border-strong:rgba(148,197,255,.26);
  --text:#eaf2ff; --muted:#9db4d4; --faint:#67809f;
  --accent:#38bdf8; --accent-text:#082f49; --accent-hover:#7dd3fc;
  --header-bg:rgba(10,17,32,.85); --nav-bg:rgba(13,22,40,.92);
  --sel:rgba(56,189,248,.35);
  --ok:#4ade80; --warn:#facc15; --info:#7dd3fc; --rose:#fda4af; --emerald:#6ee7b7;
}
[data-theme="mono"]{
  color-scheme:dark;
  --bg:#0a0a0b; --surface:#111113; --surface-2:#161618; --surface-3:#1c1c1f;
  --border:rgba(255,255,255,.08); --border-strong:rgba(255,255,255,.14);
  --text:#ededed; --muted:#a1a1aa; --faint:#71717a;
  --accent:#ededed; --accent-text:#0a0a0b; --accent-hover:#ffffff;
  --header-bg:rgba(10,10,11,.82); --nav-bg:rgba(16,16,18,.92);
  --sel:rgba(255,255,255,.22);
  --ok:#4ade80; --warn:#facc15; --info:#7dd3fc; --rose:#fda4af; --emerald:#6ee7b7;
}
[data-theme="emerald"]{
  color-scheme:dark;
  --bg:#07110d; --surface:#0c1a14; --surface-2:#12241b; --surface-3:#1a3325;
  --border:rgba(110,231,183,.16); --border-strong:rgba(110,231,183,.3);
  --text:#ecfdf5; --muted:#a3c4b2; --faint:#6b9080;
  --accent:#34d399; --accent-text:#022c22; --accent-hover:#6ee7b7;
  --header-bg:rgba(7,17,13,.85); --nav-bg:rgba(10,24,18,.92);
  --sel:rgba(52,211,153,.35);
  --ok:#4ade80; --warn:#facc15; --info:#7dd3fc; --rose:#fda4af; --emerald:#6ee7b7;
}
[data-theme="amber"]{
  color-scheme:dark;
  --bg:#140f08; --surface:#1d170e; --surface-2:#29200f; --surface-3:#362a16;
  --border:rgba(251,191,36,.16); --border-strong:rgba(251,191,36,.3);
  --text:#fff7e6; --muted:#cfbc96; --faint:#9a8a68;
  --accent:#fbbf24; --accent-text:#451a03; --accent-hover:#fcd34d;
  --header-bg:rgba(20,15,8,.85); --nav-bg:rgba(24,18,10,.92);
  --sel:rgba(251,191,36,.35);
  --ok:#4ade80; --warn:#facc15; --info:#7dd3fc; --rose:#fda4af; --emerald:#6ee7b7;
}
[data-theme="light"]{
  color-scheme:light;
  --bg:#f4f4f2; --surface:#ffffff; --surface-2:#ececea; --surface-3:#e2e2de;
  --border:rgba(15,23,42,.12); --border-strong:rgba(15,23,42,.2);
  --text:#111827; --muted:#4b5563; --faint:#8a94a6;
  --accent:#2563eb; --accent-text:#ffffff; --accent-hover:#1d4ed8;
  --header-bg:rgba(255,255,255,.85); --nav-bg:rgba(255,255,255,.94);
  --sel:rgba(37,99,235,.25);
  --ok:#16a34a; --warn:#d97706; --info:#0284c7; --rose:#e11d48; --emerald:#059669;
}
:root{
  --r-lg:12px; --r-md:8px; --r-sm:6px;
  --shadow:0 1px 2px rgba(0,0,0,.4),0 8px 24px rgba(0,0,0,.25);
  --header-h:52px; --toolbar-h:49px;
  --font:-apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,"Helvetica Neue",Arial,sans-serif;
  --mono:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace;
}
:root[data-theme="light"]{--shadow:0 1px 2px rgba(15,23,42,.07),0 8px 24px rgba(15,23,42,.08)}
*{box-sizing:border-box}
html,body{overflow-x:clip}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--text);font:400 14px/1.5 var(--font);-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}
button{font:inherit;color:inherit;background:none;border:0;cursor:pointer}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:4px}
::selection{background:var(--sel)}
.skip{position:absolute;left:-9999px;top:0;background:var(--text);color:var(--accent-text);padding:8px 12px;z-index:99}
.skip:focus{left:8px;top:8px}
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
[hidden]{display:none!important}

/* Header */
header{position:sticky;top:0;z-index:40;min-height:var(--header-h);display:flex;align-items:center;flex-wrap:wrap;gap:10px 16px;
  padding:8px 20px;background:var(--header-bg);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);border-bottom:1px solid var(--border)}
.brand{display:flex;align-items:center;gap:9px;font-weight:600;font-size:14px;letter-spacing:-.01em;white-space:nowrap}
.mark{width:24px;height:24px;border-radius:6px;background:var(--surface-3);border:1px solid var(--border-strong);
  display:grid;place-items:center;font:600 11px var(--mono);color:var(--text)}
.brand span{color:var(--faint);font-weight:400}
header .spacer{flex:1}
.hdr-actions{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.hint{display:flex;align-items:center;gap:6px;color:var(--faint);font-size:12px}
kbd{font:11px var(--mono);color:var(--muted);background:var(--surface-2);border:1px solid var(--border-strong);
  border-bottom-width:2px;border-radius:5px;padding:1px 5px;min-width:20px;text-align:center}
.status-dot{display:inline-flex;align-items:center;gap:6px;font-size:12px;color:var(--muted)}
.status-dot i{width:7px;height:7px;border-radius:50%;background:var(--ok);display:inline-block}

.wrap{max-width:1240px;margin:0 auto;padding:24px 20px 64px}
.page-head{display:flex;align-items:flex-end;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-bottom:18px}
.page-head h1{font-size:20px;font-weight:600;letter-spacing:-.02em;margin:0}
.page-head p{margin:2px 0 0;color:var(--faint);font-size:13px}
.page-head-right{display:flex;align-items:center;gap:14px;flex-wrap:wrap}
#resultCount{font:12px var(--mono);color:var(--faint)}
.theme-pick{display:inline-flex;align-items:center;gap:8px;font-size:12px;color:var(--muted)}
.theme-pick select{min-height:32px;padding:0 10px;border-radius:var(--r-md);border:1px solid var(--border-strong);
  background:var(--surface-2);color:var(--text);font:500 13px var(--font);cursor:pointer}
.theme-pick select:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.sec-tools{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.sort-pick{display:inline-flex;align-items:center;gap:8px;font-size:12px;color:var(--muted)}
.sort-pick select{min-height:32px;padding:0 10px;border-radius:var(--r-md);border:1px solid var(--border-strong);
  background:var(--surface-2);color:var(--text);font:500 13px var(--font);cursor:pointer}
.sort-pick select:focus-visible{outline:2px solid var(--accent);outline-offset:2px}

.btn{display:inline-flex;align-items:center;justify-content:center;gap:7px;min-height:36px;padding:0 14px;
  border-radius:var(--r-md);font-size:13px;font-weight:500;border:1px solid transparent;
  transition:background-color .15s ease,border-color .15s ease,color .15s ease}
.btn-primary{background:var(--accent);color:var(--accent-text)}
.btn-primary:hover{background:var(--accent-hover)}
.btn-ghost{background:var(--surface-2);border-color:var(--border-strong);color:var(--text)}
.btn-ghost:hover{background:var(--surface-3)}
.btn.copied{color:var(--ok);border-color:var(--ok)}

/* Toolbar */
.toolbar{position:sticky;top:var(--header-h);z-index:30;margin:0 -20px;padding:0 20px;
  background:var(--header-bg);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);
  border-top:1px solid var(--border);border-bottom:1px solid var(--border)}
.toolbar-in{display:flex;align-items:center;gap:16px;min-height:var(--toolbar-h);max-width:1240px;margin:0 auto}
.tabs{display:flex;gap:2px;overflow-x:auto;scrollbar-width:none;-webkit-overflow-scrolling:touch}
.tabs::-webkit-scrollbar{display:none}
.tab{padding:6px 10px;font-size:13px;color:var(--muted);border-radius:6px;white-space:nowrap;min-height:36px;
  display:inline-flex;align-items:center;transition:color .15s ease,background-color .15s ease}
.tab:hover{color:var(--text)}
.tab[aria-selected="true"]{color:var(--text);background:var(--surface-3);box-shadow:inset 0 0 0 1px var(--border-strong)}
.search{margin-left:auto;position:relative;flex:none;width:280px}
.search svg{position:absolute;left:10px;top:50%;transform:translateY(-50%);width:14px;height:14px;color:var(--faint);pointer-events:none}
.search input{width:100%;height:36px;background:var(--surface-2);border:1px solid var(--border-strong);border-radius:var(--r-md);
  color:var(--text);font:400 14px var(--font);padding:0 34px 0 32px;transition:border-color .15s ease,background-color .15s ease}
.search input::placeholder{color:var(--faint)}
.search input:focus{outline:none;border-color:var(--accent);background:var(--surface-3)}
.search kbd{position:absolute;right:8px;top:50%;transform:translateY(-50%)}

/* Sections */
main{padding-top:24px}
section{margin-bottom:32px}
.sec-head{display:flex;align-items:baseline;justify-content:space-between;gap:12px;margin-bottom:10px;flex-wrap:wrap}
.sec-head h2{font-size:14px;font-weight:600;margin:0;letter-spacing:-.01em}
.sec-head p{margin:0;color:var(--faint);font-size:12px}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.card{background:var(--surface);border:1px solid var(--border);border-radius:var(--r-lg);padding:16px;
  display:flex;flex-direction:column;gap:8px;transition:border-color .15s ease,background-color .15s ease}
.card:hover{border-color:var(--border-strong);background:var(--surface-2)}
.card-top{display:flex;align-items:center;justify-content:space-between;gap:10px}
.mini-icon{width:30px;height:30px;border-radius:7px;background:var(--surface-3);border:1px solid var(--border);
  display:grid;place-items:center;font-size:15px}
.badge{display:inline-flex;align-items:center;gap:6px;font-size:11px;color:var(--muted);border:1px solid var(--border);
  border-radius:999px;padding:2px 8px;white-space:nowrap}
.dot{width:6px;height:6px;border-radius:50%;flex:none}
.card h3{font-size:14px;font-weight:600;margin:0;letter-spacing:-.005em}
.card p{margin:0;color:var(--muted);font-size:13px}
.card-foot{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-top:auto;padding-top:6px;position:relative;z-index:1}
.card h3 a::after{content:"";position:absolute;inset:0}
.card{position:relative}
.card-foot .url{font:12px var(--mono);color:var(--faint);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.icon-btn{display:inline-flex;align-items:center;gap:6px;min-height:32px;padding:0 10px;border-radius:var(--r-sm);
  border:1px solid var(--border-strong);background:var(--surface-2);color:var(--muted);font-size:12px;font-weight:500;flex:none;
  transition:color .15s ease,border-color .15s ease,background-color .15s ease}
.icon-btn:hover{color:var(--text);background:var(--surface-3)}
.icon-btn.copied{color:var(--ok);border-color:var(--ok)}
.open-link{font-size:12px;color:var(--muted);display:inline-flex;gap:4px;align-items:center;min-height:32px;padding:0 4px}
.open-link:hover{color:var(--text)}

/* Category pills + static list */
.pills{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px}
.pill{min-height:32px;padding:0 12px;border-radius:999px;border:1px solid var(--border-strong);background:var(--surface-2);
  color:var(--muted);font-size:12px;font-weight:500;display:inline-flex;align-items:center;gap:6px;
  transition:color .15s ease,background-color .15s ease,border-color .15s ease}
.pill:hover{color:var(--text)}
.pill[aria-pressed="true"]{background:var(--accent);color:var(--accent-text);border-color:var(--accent)}
.pill .n{font:11px var(--mono);opacity:.75}
.rows{border:1px solid var(--border);border-radius:var(--r-lg);background:var(--surface);overflow:hidden}
.row{display:flex;align-items:center;gap:12px;padding:11px 14px;border-bottom:1px solid var(--border)}
.row:last-child{border-bottom:0}
.row:hover{background:var(--surface-2)}
.row-main{flex:1;min-width:0}
.row-title{font-size:13px;font-weight:500;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.row-meta{font-size:12px;color:var(--faint);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.row-meta .mono{font-family:var(--mono)}

/* Upload */
.dropzone{border:1.5px dashed var(--border-strong);border-radius:var(--r-lg);background:var(--surface);
  padding:36px 20px;text-align:center;cursor:pointer;transition:border-color .15s ease,background-color .15s ease}
.dropzone:hover,.dropzone.drag{border-color:var(--accent);background:var(--surface-2)}
.dropzone h3{margin:10px 0 4px;font-size:14px;font-weight:600}
.dropzone p{margin:0;color:var(--muted);font-size:13px}
.dropzone .types{font-size:12px;color:var(--faint);margin-top:6px}
.file-list{list-style:none;margin:12px 0 0;padding:0;text-align:left;display:none;flex-direction:column;gap:6px}
.file-list.show{display:flex}
.file-list li{display:flex;align-items:center;gap:10px;flex-wrap:wrap;background:var(--surface-2);border:1px solid var(--border);
  border-radius:var(--r-md);padding:8px 12px;font-size:13px}
.file-list .fname{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.file-list .fsize{font:12px var(--mono);color:var(--faint)}
.file-list .fstatus{font-size:12px;color:var(--muted)}
.recent-head{font-size:14px;font-weight:600;margin:22px 0 4px}
.empty{display:none;border:1px dashed var(--border-strong);border-radius:var(--r-lg);padding:32px 20px;text-align:center;color:var(--muted)}
.empty.show{display:block}
.empty strong{color:var(--text);display:block;margin-bottom:4px;font-size:14px}
.toast{position:fixed;left:50%;bottom:calc(18px + env(safe-area-inset-bottom,0px));transform:translate(-50%,16px);z-index:60;
  background:var(--surface-3);border:1px solid var(--border-strong);color:var(--text);border-radius:999px;
  padding:9px 16px;font-size:13px;box-shadow:var(--shadow);opacity:0;pointer-events:none;
  transition:opacity .18s ease,transform .18s ease}
.toast.show{opacity:1;transform:translate(-50%,0)}
.bottom-nav{display:none}

@media (max-width:1020px){ .grid{grid-template-columns:repeat(2,1fr)} }
/* ---- Mobile app shell (<=760px): compact sticky header, search-only
   sticky bar, grouped-list rows, floating dock nav. Desktop unchanged. ---- */
@media (max-width:760px){
  body{-webkit-tap-highlight-color:transparent}
  header{flex-wrap:nowrap;height:var(--header-h);padding:0 14px}
  .status-dot{display:none}
  .hint{display:none}
  .wrap{padding:14px 14px 24px}
  .page-head{flex-wrap:nowrap;align-items:center;margin-bottom:12px}
  .page-head p{display:none}
  .page-head h1{font-size:19px}
  .page-head-right{flex:none}
  .theme-pick{font-size:0}
  .theme-pick select{min-height:36px;font-size:13px}
  #resultCount{display:none}
  .toolbar{top:var(--header-h);margin:0 -14px;padding:8px 14px}
  .toolbar-in{min-height:0;flex-wrap:nowrap}
  .tabs{display:none}
  .search{width:100%;margin-left:0}
  .search input{height:44px;font-size:16px;border-radius:999px;background:var(--surface-3)}
  main{padding-top:16px}
  section{margin-bottom:24px}
  .sec-head h2{font-size:15px}
  .sec-head p{display:none}
  .sort-pick select{min-height:38px;font-size:13px}
  /* Main Pages as one grouped app list (icon left, title/desc/foot right). */
  .grid{display:block;background:var(--surface);border:1px solid var(--border);border-radius:16px;overflow:hidden;box-shadow:none}
  .card{display:grid;grid-template-columns:44px minmax(0,1fr) 18px;
    grid-template-areas:"icon title chev" "icon desc chev";
    column-gap:12px;align-items:center;padding:10px 14px;min-height:64px;
    border:0;border-bottom:1px solid var(--border);border-radius:0;background:transparent}
  .card::after{content:"›";grid-area:chev;font-size:22px;line-height:1;color:var(--faint);justify-self:end}
  .card-foot{display:none}
  .card:last-child{border-bottom:0}
  .card:hover{background:var(--surface-2)}
  .card:active{background:var(--surface-3)}
  .card-top{grid-area:icon;display:block}
  .card .badge{display:none}
  .mini-icon{width:44px;height:44px;border-radius:12px;font-size:19px}
  .card h3{grid-area:title;font-size:15px;margin:0}
  .card p{grid-area:desc;font-size:13px;line-height:1.35;white-space:nowrap;
    overflow:hidden;text-overflow:ellipsis}
  .card-foot{grid-area:foot;margin-top:6px;padding-top:0;justify-content:flex-start}
  .card-foot .url{display:none}
  /* Static rows: same grouped-list language, tighter rhythm. */
  .rows{border-radius:16px}
  .row{gap:10px;padding:12px 14px;min-height:56px}
  .row:active{background:var(--surface-3)}
  .row-title{font-size:14px}
  .pills{flex-wrap:nowrap;overflow-x:auto;padding-bottom:6px;scrollbar-width:none;-webkit-overflow-scrolling:touch}
  .pills::-webkit-scrollbar{display:none}
  .pill{flex:none;min-height:38px}
  .btn,.icon-btn,.open-link{min-height:40px}
  .dropzone{padding:24px 16px;border-radius:16px}
  /* Floating dock replaces the top tab row on mobile. */
  .bottom-nav{display:flex;position:fixed;z-index:40;
    left:12px;right:12px;bottom:calc(12px + env(safe-area-inset-bottom,0px));
    background:var(--nav-bg);backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);
    border:1px solid var(--border-strong);border-radius:22px;padding:6px;box-shadow:var(--shadow)}
  .bottom-nav button{flex:1;min-height:48px;border-radius:16px;color:var(--muted);font-size:11px;font-weight:600;
    display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;
    transition:background-color .15s ease,color .15s ease}
  .bottom-nav button:active{background:var(--surface-3)}
  .bottom-nav button svg{width:19px;height:19px}
  .bottom-nav button[aria-selected="true"]{color:var(--accent-text);background:var(--accent)}
  body{padding-bottom:calc(92px + env(safe-area-inset-bottom,0px))}
  .toast{bottom:calc(100px + env(safe-area-inset-bottom,0px))}
}
@media (max-width:400px){
  .pin-actions .btn{flex:1}
  .page-head h1{font-size:18px}
}
@media (prefers-reduced-motion:reduce){
  html{scroll-behavior:auto}
  *,*::before,*::after{transition:none!important;animation:none!important}
}
"""

# Applied in <head> before first paint so the saved theme never flashes.
THEME_BOOT_SCRIPT = r"""
<script>
(function(){try{var t=localStorage.getItem('cronTheme');if(!t){t=window.matchMedia('(prefers-color-scheme: light)').matches?'light':'sky';}document.documentElement.dataset.theme=t;}catch(e){document.documentElement.dataset.theme='sky';}})();
</script>
"""

JS = r"""
(function(){
  "use strict";
  /* ---------- Theme picker ---------- */
  var themeSelect=document.getElementById("themeSelect");
  function setTheme(t,announce){
    document.documentElement.dataset.theme=t;
    try{localStorage.setItem("cronTheme",t);}catch(e){}
    if(themeSelect) themeSelect.value=t;
    if(announce) showToast("Theme: "+t);
  }
  if(themeSelect){
    themeSelect.value=document.documentElement.dataset.theme||"sky";
    themeSelect.addEventListener("change",function(){ setTheme(themeSelect.value,true); });
  }

  var view="all", cat="all";
  var search=document.getElementById("searchInput");
  var countEl=document.getElementById("resultCount");
  var empty=document.getElementById("emptyState");
  var toast=document.getElementById("toast");
  var toastTimer=null;
  function showToast(msg){
    toast.textContent=msg; toast.classList.add("show");
    clearTimeout(toastTimer); toastTimer=setTimeout(function(){toast.classList.remove("show");},1800);
  }
  function esc(s){return String(s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});}
  function apply(){
    if(!search) return;
    var q=search.value.trim().toLowerCase();
    var visible=0;
    document.querySelectorAll(".searchable").forEach(function(el){
      var hay=(el.getAttribute("data-search")||"")+" "+el.textContent.toLowerCase();
      var matchQ=!q||hay.indexOf(q)>-1;
      var sec=el.closest("[data-section]");
      var catOk=true;
      if(sec&&sec.getAttribute("data-section")==="static"&&el.getAttribute("data-category")){
        catOk=(cat==="all"||el.getAttribute("data-category")===cat);
      }
      var show=matchQ&&catOk;
      el.hidden=!show;
      if(show) visible++;
    });
    document.querySelectorAll("[data-section]").forEach(function(sec){
      var name=sec.getAttribute("data-section");
      var viewOk=(view==="all"||view===name);
      var anyVisible=sec.querySelector(".searchable:not([hidden])")!==null;
      var filtered=q||(name==="static"&&cat!=="all");
      sec.hidden=!viewOk||(filtered&&!anyVisible&&viewOk);
    });
    empty.classList.toggle("show",visible===0);
    countEl.textContent=(q||cat!=="all") ? visible+" result"+(visible===1?"":"s") : "";
  }
  function setView(v){
    view=v;
    document.querySelectorAll(".tabs .tab, .bottom-nav button").forEach(function(b){
      if(b.getAttribute("data-view")) b.setAttribute("aria-selected", b.getAttribute("data-view")===v?"true":"false");
    });
    apply();
  }
  document.querySelectorAll("[data-view]").forEach(function(b){
    b.addEventListener("click",function(){ setView(b.getAttribute("data-view")); });
  });
  if(location.hash){
    var h=location.hash.replace("#","");
    if(["all","main","static","upload"].indexOf(h)>-1) view=h;
  }
  document.querySelectorAll(".pill").forEach(function(p){
    p.addEventListener("click",function(){
      cat=p.getAttribute("data-cat");
      document.querySelectorAll(".pill").forEach(function(x){x.setAttribute("aria-pressed",x===p?"true":"false");});
      if(cat!=="all"&&view!=="static") setView("static"); else apply();
    });
  });
  if(search) search.addEventListener("input",apply);
  var clearBtn=document.getElementById("clearSearch");
  if(clearBtn) clearBtn.addEventListener("click",function(){
    search.value=""; cat="all";
    document.querySelectorAll(".pill").forEach(function(x){x.setAttribute("aria-pressed",x.getAttribute("data-cat")==="all"?"true":"false");});
    search.focus(); apply();
  });
  document.addEventListener("keydown",function(e){
    var tag=(e.target&&e.target.tagName)||"";
    var typing=tag==="INPUT"||tag==="TEXTAREA"||tag==="SELECT";
    if(e.key==="/"&&!typing&&search){ e.preventDefault(); search.focus(); search.select(); }
    if(e.key==="Escape"&&document.activeElement===search){ search.value=""; apply(); search.blur(); }
  });

  /* ---------- Static files sort (newest default, persisted) ---------- */
  var sortSelect=document.getElementById("sortSelect");
  var staticRows=document.getElementById("staticRows");
  function sortRows(mode){
    if(!staticRows) return;
    var rows=Array.prototype.slice.call(staticRows.querySelectorAll(".row"));
    rows.sort(function(a,b){
      if(mode==="oldest") return (+a.getAttribute("data-mtime"))-(+b.getAttribute("data-mtime"));
      if(mode==="name") return (a.getAttribute("data-title")||"").localeCompare(b.getAttribute("data-title")||"");
      if(mode==="largest") return (+b.getAttribute("data-size"))-(+a.getAttribute("data-size"));
      if(mode==="smallest") return (+a.getAttribute("data-size"))-(+b.getAttribute("data-size"));
      return (+b.getAttribute("data-mtime"))-(+a.getAttribute("data-mtime")); /* newest */
    });
    rows.forEach(function(r){ staticRows.appendChild(r); });
  }
  if(sortSelect){
    var savedSort=null;
    try{ savedSort=localStorage.getItem("cronSort"); }catch(e){}
    if(savedSort && ["newest","oldest","name","largest","smallest"].indexOf(savedSort)>-1){
      sortSelect.value=savedSort; sortRows(savedSort);
    }
    sortSelect.addEventListener("change",function(){
      sortRows(sortSelect.value);
      try{ localStorage.setItem("cronSort",sortSelect.value); }catch(e){}
    });
  }

  /* ---------- Copy link ---------- */
  function copyText(text){
    if(navigator.clipboard&&navigator.clipboard.writeText) return navigator.clipboard.writeText(text);
    return new Promise(function(res){
      var ta=document.createElement("textarea"); ta.value=text; ta.style.position="fixed"; ta.style.opacity="0";
      document.body.appendChild(ta); ta.select();
      try{document.execCommand("copy");}catch(_){}
      document.body.removeChild(ta); res();
    });
  }
  function bindCopy(scope){
    (scope||document).querySelectorAll(".copy-btn").forEach(function(btn){
      if(btn.dataset.bound) return; btn.dataset.bound="1";
      btn.addEventListener("click",function(){
        var path=btn.getAttribute("data-copy");
        var url=path.charAt(0)==="/"?location.origin+path:path;
        copyText(url).then(function(){
          var old=btn.textContent; btn.textContent="Copied ✓"; btn.classList.add("copied");
          showToast("Link copied — "+path);
          setTimeout(function(){ btn.textContent=old; btn.classList.remove("copied"); },1600);
        });
      });
    });
  }
  bindCopy(document);

  /* ---------- Upload & share (real /admin/upload) ---------- */
  var dz=document.getElementById("dropzone"), fi=document.getElementById("fileInput"),
      list=document.getElementById("uploadList"), recentList=document.getElementById("recentList"),
      recentEmpty=document.getElementById("recentEmpty"), statusEl=document.getElementById("uploadStatus");
  function fmt(n){ if(n<1024) return n+" B"; if(n<1048576) return (n/1024).toFixed(1)+" KB"; return (n/1048576).toFixed(2)+" MB"; }
  function fileActions(url){
    return '<span style="display:flex;gap:6px;flex-wrap:wrap">'
      +'<a class="btn btn-ghost" href="'+esc(url)+'" target="_blank" rel="noopener">View ↗</a>'
      +'<a class="btn btn-ghost" href="'+esc(url)+'" download>Download</a>'
      +'<button type="button" class="btn btn-ghost copy-btn" data-copy="'+esc(url)+'">Copy link</button></span>';
  }
  async function uploadOne(file,pwd){
    var li=document.createElement("li");
    li.className="searchable"; li.setAttribute("data-search",file.name);
    li.innerHTML='<span class="fname">'+esc(file.name)+'</span><span class="fsize">'+fmt(file.size)+'</span><span class="fstatus">Uploading…</span>';
    list.prepend(li); list.classList.add("show");
    var fd=new FormData(); fd.append("file",file);
    try{
      var res=await fetch("/admin/upload",{method:"POST",headers:{"X-Admin-Secret":pwd},body:fd});
      var data=await res.json();
      if(res.ok){
        li.innerHTML='<span class="fname">✓ '+esc(data.filename)+'</span>'+fileActions(data.url);
        if(statusEl){statusEl.textContent="Uploaded — shareable URL ready.";}
        showToast("Uploaded "+data.filename);
      }else{
        li.innerHTML='<span class="fname">'+esc(file.name)+'</span><span class="fstatus">'+esc(data.detail||("HTTP "+res.status))+'</span>';
        if(res.status===401){ try{sessionStorage.removeItem("admin_secret");}catch(e){} }
      }
    }catch(e){
      li.innerHTML='<span class="fname">'+esc(file.name)+'</span><span class="fstatus">Failed: '+esc(e.message)+'</span>';
    }
    bindCopy(li); apply();
  }
  async function uploadFiles(fileList){
    var pwd=null;
    try{ pwd=sessionStorage.getItem("admin_secret"); }catch(e){}
    if(!pwd){
      pwd=prompt("Enter admin secret:");
      if(!pwd) return;
      try{ sessionStorage.setItem("admin_secret",pwd); }catch(e){}
    }
    for(var i=0;i<fileList.length;i++) await uploadOne(fileList[i],pwd);
    loadRecent();
  }
  async function loadRecent(){
    if(!recentList) return;
    try{
      var res=await fetch("/admin/static/uploads/status");
      if(!res.ok) return;
      var data=await res.json();
      var files=(data.files||[]).slice(0,15);
      if(!files.length) return;
      if(recentEmpty) recentEmpty.hidden=true;
      recentList.innerHTML=files.map(function(f){
        var url="/uploads/"+encodeURIComponent(f.name).replace(/%2F/g,"/");
        return '<li class="searchable" data-search="'+esc(f.name)+'"><span class="fname">📄 '+esc(f.name)+'</span><span class="fsize">'+fmt(f.size)+'</span>'+fileActions(url)+'</li>';
      }).join("");
      recentList.classList.add("show");
      bindCopy(recentList); apply();
    }catch(e){}
  }
  if(dz&&fi){
    dz.addEventListener("click",function(e){ if(!e.target.closest("a,button,li")) fi.click(); });
    dz.addEventListener("keydown",function(e){ if(e.key==="Enter"||e.key===" "){ e.preventDefault(); fi.click(); }});
    fi.addEventListener("change",function(){ if(fi.files.length) uploadFiles(fi.files); fi.value=""; });
    ["dragenter","dragover"].forEach(function(ev){ dz.addEventListener(ev,function(e){ e.preventDefault(); dz.classList.add("drag"); }); });
    ["dragleave","drop"].forEach(function(ev){ dz.addEventListener(ev,function(e){ e.preventDefault(); dz.classList.remove("drag"); }); });
    dz.addEventListener("drop",function(e){ if(e.dataTransfer&&e.dataTransfer.files.length) uploadFiles(e.dataTransfer.files); });
  }
  loadRecent();
  apply();
})();
"""


def render_homepage(static_dir: Path) -> str:
    directories: List[Dict[str, Any]] = []
    total_files = 0
    total_bytes_all = 0

    if static_dir.exists():
        for sub in sorted(static_dir.iterdir()):
            if sub.is_dir() and sub.name not in ROUTER_OWNED_SLUGS:
                meta = extract_dir_meta(sub)
                directories.append(meta)
                total_files += meta["file_count"]
                total_bytes_all += meta["total_bytes"]

    total_mb = total_bytes_all / (1024 * 1024)
    total_label = (
        f"{total_mb:.2f} MB" if total_bytes_all > 1024 * 1024
        else f"{total_bytes_all / 1024:.2f} KB"
    )

    cat_counts: Dict[str, int] = {}
    for d in directories:
        cat_counts[d["category_id"]] = cat_counts.get(d["category_id"], 0) + 1

    # Main app cards (Prompt Library + Twitter Posts first, like all others).
    main_cards_html = "".join([
        f"""
        <article class="card searchable" data-search="{html.escape(app['title'])} {html.escape(app['description'])} {html.escape(app['url'])}">
          <div class="card-top">
            <span class="mini-icon" aria-hidden="true">{app['icon']}</span>
            <span class="badge"><span class="dot" style="background:{BADGE_DOT_VAR.get(app['badge_color'], 'var(--muted)')}"></span>{html.escape(app['badge'])}</span>
          </div>
          <h3><a href="{html.escape(app['url'])}">{html.escape(app['title'])}</a></h3>
          <p>{html.escape(app['description'])}</p>
          <div class="card-foot">
            <span class="url">{html.escape(app['url'])}</span>
            <span style="display:flex;gap:6px;align-items:center">
              <button class="icon-btn copy-btn" type="button" data-copy="{html.escape(app['url'])}">Copy</button><a class="open-link" href="{html.escape(app['url'])}">Open →</a>
            </span>
          </div>
        </article>
        """
        for app in MAIN_PAGES
    ])

    # Static directory rows (real data), newest-first by default.
    dirs_sorted = sorted(directories, key=lambda d: d["newest_mtime"], reverse=True)
    dirs_html = "".join([
        f"""
        <div class="row searchable" data-category="{html.escape(d['category_id'])}" data-mtime="{d['newest_mtime']}" data-size="{d['total_bytes']}" data-title="{html.escape(d['slug'].lower())}" data-search="{html.escape(d['title'])} {html.escape(d['slug'])} {html.escape(d['category_name'])}">
          <div class="row-main">
            <div class="row-title">{d['category_icon']} {html.escape(d['title'])}</div>
            <div class="row-meta">{html.escape(d['category_name'])} · <span class="mono">/{html.escape(d['slug'])}</span> · {d['file_count']} files · {html.escape(d['total_size'])} · {html.escape(d['exts'])}</div>
          </div>
          <button class="icon-btn copy-btn" type="button" data-copy="{html.escape(d['url'])}">Copy</button><a class="open-link" href="{html.escape(d['url'])}" aria-label="Open {html.escape(d['title'])}">Open →</a>
        </div>
        """
        for d in dirs_sorted
    ]) or '<p style="padding:16px;color:var(--muted)">No hosted directories yet — upload assets below.</p>'

    # Category filter pills.
    filter_pills_html = [
        f'<button class="pill" type="button" data-cat="all" aria-pressed="true">All Files <span class="n">{len(directories)}</span></button>'
    ]
    for cat in CATEGORIES:
        if cat["id"] == "all":
            continue
        count = cat_counts.get(cat["id"], 0)
        if count > 0:
            filter_pills_html.append(
                f'<button class="pill" type="button" data-cat="{cat["id"]}" aria-pressed="false">{html.escape(cat["name"])} <span class="n">{count}</span></button>'
            )
    categories_html = "".join(filter_pills_html)

    theme_options = "".join([
        f'<option value="{html.escape(t)}"{" selected" if t == "sky" else ""}>{label}</option>'
        for t, label in [
            ("sky", "Sky"),
            ("mono", "Mono"),
            ("emerald", "Emerald"),
            ("amber", "Amber"),
            ("light", "Light"),
        ]
    ])

    return f"""<!DOCTYPE html>
<html lang="en" data-theme="sky">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<meta name="color-scheme" content="dark light">
<meta name="theme-color" media="(prefers-color-scheme: dark)" content="#0a1120">
<meta name="theme-color" media="(prefers-color-scheme: light)" content="#f4f4f2">
<meta name="apple-mobile-web-app-capable" content="yes">
<title>Cron System — Home</title>
<link rel="icon" type="image/svg+xml" href="/icons/ghost.svg">
{THEME_BOOT_SCRIPT}
<style>{CSS}</style>
</head>
<body>
<a class="skip" href="#content">Skip to content</a>

<header>
  <a class="brand" href="/" aria-label="Cron System home"><span class="mark" aria-hidden="true">~/</span>Cron <span>System</span></a>
  <div class="spacer"></div>
  <div class="hdr-actions">
    <span class="status-dot"><i aria-hidden="true"></i>Online</span>
    <span class="hint">Press <kbd>/</kbd> to search</span>
    <a class="btn btn-ghost" href="/api/jobs" style="min-height:32px">Engine</a>
  </div>
</header>

<div class="wrap" id="content">
  <div class="page-head">
    <div>
      <h1>Home</h1>
      <p>Main apps, hosted files, and shared assets — one place. {len(directories)} static folders · {total_files} files · {total_label}.</p>
    </div>
    <div class="page-head-right">
      <span id="resultCount" role="status" aria-live="polite"></span>
      <label class="theme-pick">Theme
        <select id="themeSelect" aria-label="Colour theme">
          {theme_options}
        </select>
      </label>
    </div>
  </div>

  <div class="toolbar">
    <div class="toolbar-in">
      <nav class="tabs" role="tablist" aria-label="View">
        <button class="tab" role="tab" data-view="all" aria-selected="true">All Overview</button>
        <button class="tab" role="tab" data-view="main" aria-selected="false">Main Pages ({len(MAIN_PAGES)})</button>
        <button class="tab" role="tab" data-view="static" aria-selected="false">Static Files ({len(directories)})</button>
        <button class="tab" role="tab" data-view="upload" aria-selected="false">Upload &amp; Share</button>
      </nav>
      <label class="search">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
        <span class="sr-only">Search pages and files</span>
        <input id="searchInput" type="search" placeholder="Search pages, files…" autocomplete="off" aria-label="Search pages and files">
        <kbd aria-hidden="true">/</kbd>
      </label>
    </div>
  </div>

  <main>
    <section data-section="main" aria-labelledby="mainH">
      <div class="sec-head"><h2 id="mainH">Main Pages</h2><p>The apps you open every day.</p></div>
      <div class="grid">
        {main_cards_html}
      </div>
    </section>

    <section data-section="static" aria-labelledby="staticH">
      <div class="sec-head"><h2 id="staticH">Static Files</h2><div class="sec-tools"><p>Hosted folders — decks, articles, research, and assets.</p><label class="sort-pick">Sort
        <select id="sortSelect" aria-label="Sort static files">
          <option value="newest" selected>Newest first</option>
          <option value="oldest">Oldest first</option>
          <option value="name">Name A–Z</option>
          <option value="largest">Largest first</option>
          <option value="smallest">Smallest first</option>
        </select>
      </label></div></div>
      <div class="pills" role="group" aria-label="Filter static files by category">
        {categories_html}
      </div>
      <div class="rows" id="staticRows">
        {dirs_html}
      </div>
    </section>

    <section data-section="upload" aria-labelledby="uploadH">
      <div class="sec-head"><h2 id="uploadH">Upload &amp; Share</h2><p>Drop a file to share it by link.</p></div>
      <div class="dropzone" id="dropzone" tabindex="0" role="button" aria-label="Choose files to upload">
        <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true" style="margin:0 auto;color:var(--faint)"><path d="M12 16V4m0 0 4 4m-4-4L8 8"/><path d="M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3"/></svg>
        <h3>Drag files here, or click to browse</h3>
        <p>Max 50MB each. HTML, PDF, PPT / PPTX, DOC / DOCX, XLS / XLSX, CSV, TXT, images, audio, video, ZIP.</p>
        <input id="fileInput" type="file" multiple class="sr-only" aria-label="Choose files">
        <ul class="file-list" id="uploadList" aria-live="polite"></ul>
        <p id="uploadStatus" role="status" style="margin-top:10px;font-size:12px;color:var(--faint)"></p>
      </div>
      <h2 class="recent-head">Recent uploads</h2>
      <p id="recentEmpty" style="color:var(--faint);font-size:13px;margin:4px 0 0">Latest shareable files from /uploads — View, Download, or Copy link to share anywhere.</p>
      <ul class="file-list" id="recentList"></ul>
    </section>

    <div class="empty" id="emptyState">
      <strong>Nothing matches that search.</strong>
      Try a different word, or press <kbd>Esc</kbd> to clear.
      <div style="margin-top:14px"><button class="btn btn-ghost" type="button" id="clearSearch">Clear search</button></div>
    </div>
  </main>
</div>

<nav class="bottom-nav" role="tablist" aria-label="View (mobile)">
  <button type="button" data-view="all" aria-selected="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>All</button>
  <button type="button" data-view="main" aria-selected="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18"/></svg>Main</button>
  <button type="button" data-view="static" aria-selected="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg>Files</button>
  <button type="button" data-view="upload" aria-selected="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 16V4m0 0 4 4m-4-4L8 8"/><path d="M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3"/></svg>Upload</button>
</nav>

<div class="toast" id="toast" role="status" aria-live="polite"></div>

<script>{JS}</script>
</body>
</html>
"""
