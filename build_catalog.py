"""
Skill Library Catalog Generator
--------------------------------
Indexes every SKILL.md already on disk (no copying) into a tiered catalog:
  - INDEX.md            : tiny top-level map (shelves + counts + when-to-use)
  - shelves/<genre>.md  : per-shelf table (skill | description | path)

Books stay where they live (plugins/cache, skills/). The catalog only points.
Run:  python build_catalog.py
"""
import os, re, json, difflib
from collections import defaultdict
import library_core as core

ROOT = core.ROOT
OUT = core.LIB
SHELF_DIR = os.path.join(OUT, "shelves")

# Sources to index. cache/ holds the deduplicated marketplace skills; skills/ holds installed.
SOURCES = [
    os.path.join(ROOT, "skills"),
    os.path.join(OUT, "books"),            # restored skills, stable paths the library owns
    os.path.join(ROOT, "plugins", "cache"),
]
COMMANDS_DIR = os.path.join(ROOT, "commands")
# Command collections moved out of Claude Code's listing; indexed like commands/.
BOOK_COMMANDS_DIR = os.path.join(OUT, "books", "commands")
COMMANDS_DIRS = [COMMANDS_DIR, BOOK_COMMANDS_DIR]

# Skip localized copies (docs/ja-JP/, docs/zh-CN/, …) — keep canonical English only.
LOCALE_SKIP = re.compile(r"[\\/]docs[\\/][a-z]{2}-[A-Z]{2}[\\/]")

# Path-based prior: skills from a single-topic marketplace get that shelf directly,
# before keyword guessing (far more reliable for the big monothematic marketplaces).
PATH_SHELF = [
    ("anthropic-cybersecurity-skills", "security"),
    ("claude-for-financial-services",  "trading-finance"),
    ("academic-research-skills",       "research-academic"),
    ("database-lookup",                "database-lookup"),
    ("paper-lookup",                   "research-academic"),
]

# Genre rules: (shelf, [keywords]) checked in order against namespace+name+description.
# Order matters: first match wins, so put specific/user-priority shelves before broad ones.
GENRES = [
    ("career",            ["resume", "cover letter", "career-ops", "career", "job search", "job board", "interview prep", "applicant", "recruit", "bewerb", "hiring", "postuler", "aplicar", "ats-optim"]),
    ("trading-finance",   ["trader", "trading", "market", "portfolio", "equity", "stock", "financial", "finance", "backtest", "earnings", "sec-edgar", "alphavantage", "fred", "polymarket", "valuation", "comps"]),
    ("research-academic", ["literature", "citation", "pubmed", "arxiv", "scholar", "research paper", "paper database", "paper-lookup", "preprint", "scientific writing", "peer-review", "hypothesis", "academic", "biorxiv", "crossref", "openalex", "semantic scholar", "systematic review",
                            "scientific-writing:", "scientific-schematics:", "scientific-brainstorming:", "exploratory-data-analysis:",
                            "brainstorming-research-ideas", "creative-thinking-for-research", "ara-research",
                            "imrad", "bioinformatics", "genomics", "proteomics", "metabolomics", "spectroscopy formats",
                            "synthesize research", "research findings", "research provenance", "uspto"]),
    ("database-lookup",   ["database-lookup", "uniprot", "ensembl", "ncbi", "genome", "clinvar", "drugbank", "chembl", "worldbank", "eurostat", "geo dataset", "pdb structure", "kegg", "patent database", "trademark data"]),
    ("healthcare",        ["healthcare", "healthcare-cdss", "healthcare-emr", "healthcare-phi", "clinical decision support", "emr/ehr", "ehr development", "phi compliance", "hipaa-compliant", "medical record", "patient data"]),
    ("network-homelab",   ["homelab", "cisco ios", "wireguard vpn", "pihole", "pi-hole", "network-bgp", "network-interface-health", "vlan segmentation", "bgp troubleshooting"]),
    ("security",          ["security", "cyber", "pentest", "penetration", "vulnerab", "exploit", "malware", "ransomware", "phishing", "threat", "owasp", "forensic", "incident", "dfir", "intrusion", "exfiltration", "persistence", "lateral movement", "privilege escalation", "ioc", "indicators of compromise", "c2", "beacon", "yara", "siem", "edr", "wireshark", "volatility", "registry artifact", "evtx", "active directory", "kerberos", "acl abuse", "disk image", "memory dump", "packet", "netflow", "rootkit", "bootkit", "shellcode", "obfuscat", "cobalt strike", "mitre", "att&ck", "hardening", "secrets-scan", "csp", "audit log", "reverse engineer", "binary analysis"]),
    ("swarm-memory",      ["swarm", "hive-mind", "hive mind", "agentdb", "memory bank", "reasoningbank", "consensus", "orchestrat", "multi-agent", "flow-nexus", "vector search", "semantic memory", "neural train", "byzantine", "raft", "coordination",
                            "memory:", "training:", "continuous-learning", "memory-search", "sparse+dense", "graph rag", "v3 performance"]),
    ("claude-workflow",   ["claude code", "claude-flow", "slash command", "hooks automation", "pre-task hook", "post-edit hook", "mcp server", "skill-builder", "skill builder", "build a skill", "gsd", "sparc", "session restore", "session memory", "toolkit", "plan-phase", "checkpoint", "subagent", "hook ",
                            "hooks:", "workflows:", "automation:", "monitoring:", "verify:", "stream-chain:", "optimization:",
                            "pair:", "analysis:", "agents:", "dispatching-parallel", "continuous-agent", "intelligence-route",
                            "token-budget", "strategic-compact", "gateguard", "safety-guard", "write-a-skill",
                            "skill-creator", "skill-comply", "rules-distill", "using-superpowers", "nanoclaw", "ecc-guide",
                            "council", "team-builder", "writing-skills:", "brainstorming:skill", "observer ",
                            "mattpocock-skills:", "obsidian-skills:", "commands:", "mcp-builder:", "messages-ops",
                            "research-ops", "worker-bench", "worker-integrat", "truth:", "agent-sort",
                            "graphify:", "production-readiness audit", "truth scores"]),
    ("ai-agents-llm",     ["llm", "large language model", "prompt engineer", "rag pipeline", "retrieval augmented", "agent harness", "agentic", "ai agent", "ai-agent", "fine-tun", "model serving", "model inference", "tool calling", "function calling", "chatbot", "claude api", "openai", "anthropic api", "agent eval", "eval harness", "context engineering", "few-shot", "system prompt", "diffusion model", "image generation", "text-to-image",
                            "dspy", "chroma", "pinecone", "weights-and-biases", "swanlab", "transformer-lens",
                            "constitutional ai", "constitutional-ai", "miles-rl", "sentencepiece", "segment-anything",
                            "kg-extract", "kg-traverse", "knowledge graph", "experiment-tracking",
                            "exa-search", "neural search", "knowledge-ops", "research-lookup:",
                            "embedding database", "vector database", "prompt-optimizer"]),
    ("data-ml",           ["data analysis", "statistic", "exploratory data", "machine learning", "dataset", "scikit", "pytorch", "transformers", "neural network", "visualization", "matplotlib", "regression", "clustering", "embedding model", "feature engineer", "computer vision", "image classification", "object detection", "nlp pipeline"]),
    ("gpu-scientific",    ["gpu", "cuda", "cupy", "cudf", "numba", "matlab", "sympy", "networkx", "simpy", "pymoo", "scientific comput", "simulation"]),
    ("supply-chain",      ["customs", "trade compliance", "logistics-exception", "energy-procurement", "carrier-relationship", "reverse-logistics", "production-scheduling", "quality-nonconformance", "customer-billing-ops", "supply chain", "freight"]),
    ("ui-design",         ["design system", "design-system", "accessibility wcag", "wcag 2", "liquid-glass", "make-interfaces-feel", "icon-gen", "ui/ux", "inclusive digital"]),
    ("docs-content",      ["docx", "pptx", "pdf", "xlsx", "spreadsheet", "presentation", "slides", "poster", "markdown", "mermaid", "document generation", "technical writing", "latex", "report formatting",
                            "manim", "videodb", "api-docs", "doc-gen", "dashboard-builder", "video explainer"]),
    ("writing-content",   ["blog post", "copywriting", "content writing", "marketing copy", "seo content", "newsletter", "social media", "humaniz", "ghostwrit", "content strategy", "storytelling", "editorial", "article draft", "rewrite",
                            "crosspost", "brand-voice", "brand voice", "x/twitter", "twitter api", "x-api", "multi-platform content"]),
    ("web-automation",    ["browser", "scrape", "playwright", "firecrawl", "crawl", "selenium", "screenshot", "web automation"]),
    ("github-devops",     ["github", "pull request", "ci/cd", "pipeline", "deploy", "docker", "kubernetes", "release", "workflow automation", "devops", "terraform", "git workflow", "commit", "changelog", "jira"]),
    ("coding-eng",        ["code review", "refactor", "testing", "debug", "rest api", "graphql", "lint", "typescript", "python", "rust", "golang", "react", "frontend", "backend", "tdd", "microservice", "architecture", "planning",
                            "mattpocock", "bun-runtime", "bun runtime", "nuxt4", "redis-patterns", "clickhouse", "postgres-patterns",
                            "database-migrations", "kotlin-patterns", "kotlin-exposed", "jpa-patterns", "compose-multiplatform",
                            "dotnet-patterns", "perl-patterns", "swift-concurrency", "finishing-a-development",
                            "using-git-worktrees", "requesting-code-review:", "writing-plans:", "search-first:",
                            "test-driven-development:", "repo-scan", "production-audit", "evm-", "dotenv",
                            "content-hash-cache", "nextjs-turbopack", "vite-patterns", "vite build",
                            "social-graph", "pair program", "product-lens", "customer-billing",
                            "laravel-plugin", "ios-icon", "swift-concurrency", "compose-multiplatform"]),
]

def parse_frontmatter(path):
    """Return (name, description) from a SKILL.md, or (None, None)."""
    try:
        fields, _ = core.parse(core.read_text(path))
    except OSError:
        return None, None
    # no name -> folder name; no description -> first real line of the text
    return fields.get("name") or os.path.basename(os.path.dirname(path)), fields.get("description", "")

def first_line_desc(path):
    """First meaningful prose line of a command .md (skip headings/frontmatter/blanks)."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            in_fm = False
            for line in f:
                s = line.strip()
                if s == "---":
                    in_fm = not in_fm
                    continue
                if in_fm or not s or s.startswith(("#", "<!--", "```", "|", "-", ">")):
                    continue
                return s[:140]
    except Exception:
        pass
    return ""

def classify(name, desc, rel=""):
    pl = rel.lower()
    for marker, shelf in PATH_SHELF:           # path prior wins
        if marker in pl:
            return shelf
    # the name decides first; long descriptions mention many topics
    plain = name.lower().replace("-", " ")
    for part in (name.lower() + " " + plain, (name + " " + desc).lower()):
        for shelf, kws in GENRES:
            for kw in kws:
                if re.search(r"(?<![a-z0-9])" + re.escape(kw), part):
                    return shelf
    return "other"

# Names to leave out by hand, for example the same skill under two unrelated names.
HIDE = set()


def duplicates(entries):
    """Names to leave out: exact copies, and older versions of the same skill (x / x:SKILL).
    Files stay on disk; only the catalog skips them."""
    def text(e):
        return core.parse(core.read_text(os.path.join(ROOT, e["path"])))[1].split()

    drop, first, by_name = set(), {}, {e["name"]: e for e in entries}
    for e in entries:
        if e["name"] in HIDE:
            drop.add(e["name"])
            continue
        key = " ".join(text(e))
        if len(key) > 300 and first.setdefault(key, e["name"]) != e["name"]:
            drop.add(e["name"])
    for name, e in by_name.items():
        twin = by_name.get(name + ":SKILL")
        if twin and not drop & {name, twin["name"]}:
            a, b = text(e), text(twin)
            if difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() >= 0.80:
                drop.add(twin["name"] if len(a) >= len(b) else name)   # keep the fuller one
    return drop


def main():
    os.makedirs(SHELF_DIR, exist_ok=True)
    seen = set()
    shelves = defaultdict(list)  # shelf -> list of (name, desc, path)
    entries = []                 # flat list with FULL desc, for the search index
    total = 0
    for src in SOURCES:
        if not os.path.isdir(src):
            continue
        for dirpath, _, files in os.walk(src):
            if "SKILL.md" in files:
                p = os.path.join(dirpath, "SKILL.md")
                if LOCALE_SKIP.search(p):     # skip ja-JP/zh-CN/etc. localized copies
                    continue
                if p.startswith(BOOK_COMMANDS_DIR + os.sep):  # pass 2 indexes these
                    continue
                name, desc = parse_frontmatter(p)
                if not name:
                    continue
                key = name.lower().strip()
                if key in seen:        # dedupe by skill name
                    continue
                seen.add(key)
                desc = desc or first_line_desc(p)
                rel = os.path.relpath(p, ROOT)
                shelf = classify(name, desc, rel)
                short = (desc[:140] + "…") if len(desc) > 140 else desc
                shelves[shelf].append((name, short, rel))
                entries.append({"name": name, "shelf": shelf, "desc": desc, "path": rel,
                                "kind": "reference" if core.is_reference(rel) else "skill"})
                total += 1

    # Pass 2: command-namespace skills (commands/<namespace>/<name>.md → also slash commands)
    for commands_dir in COMMANDS_DIRS:
        if not os.path.isdir(commands_dir):
            continue
        for dirpath, _, files in os.walk(commands_dir):
            for fn in files:
                if not fn.endswith(".md") or fn.startswith("_"):
                    continue
                p = os.path.join(dirpath, fn)
                rel = os.path.relpath(p, ROOT)
                ns = os.path.relpath(dirpath, commands_dir).split(os.sep)[0]
                if ns == ".":
                    ns = "commands"
                name, desc = parse_frontmatter(p)
                base = os.path.splitext(fn)[0]
                if not name or name == os.path.basename(dirpath):
                    name = f"{ns}:{base}"
                if not desc:                      # fall back to first real heading/line
                    desc = first_line_desc(p)
                key = name.lower().strip()
                if key in seen:
                    continue
                seen.add(key)
                shelf = classify(ns + " " + name, desc, rel)   # namespace helps routing
                short = (desc[:140] + "…") if len(desc) > 140 else desc
                shelves[shelf].append((name, short, rel))
                entries.append({"name": name, "shelf": shelf, "desc": desc, "path": rel,
                                "kind": "reference" if core.is_reference(rel) else "skill"})
                total += 1

    drop = duplicates(entries)
    entries = [e for e in entries if e["name"] not in drop]
    shelves = {s: [x for x in items if x[0] not in drop] for s, items in shelves.items()}
    total = len(entries)
    print(f"Left out {len(drop)} duplicates: {', '.join(sorted(drop))}")

    old = os.path.join(OUT, "catalog.json")
    if os.path.exists(old) and "--force" not in os.sys.argv:
        with open(old, encoding="utf-8") as f:
            before = len(json.load(f))
        if total < before * 0.8:
            raise SystemExit(f"STOP: found {total} entries, the catalog has {before}. Nothing written (use --force to allow).")

    # Write per-shelf files
    use_when = {
        "career": "job search, CV/resume, cover letters, applications, interviews",
        "trading-finance": "trading bots, markets, portfolios, equity/finance research, backtests",
        "security": "security audits, pentesting, vuln research, forensics, hardening",
        "research-academic": "literature reviews, citations, papers, scientific writing/schematics, hypotheses",
        "database-lookup": "querying scientific/financial/public databases by ID or term",
        "healthcare": "clinical decision support, EMR/EHR patterns, HIPAA/PHI compliance",
        "network-homelab": "homelab setup, Cisco IOS, WireGuard VPN, Pi-hole DNS, BGP diagnostics",
        "ai-agents-llm": "building/evaluating AI agents & LLM apps, prompts, RAG, fine-tuning, DSPy, vector DBs",
        "data-ml": "data analysis, statistics, EDA, ML pipelines, visualization, CV/NLP",
        "gpu-scientific": "GPU/CUDA, MATLAB, symbolic math, simulation, scientific computing",
        "supply-chain": "logistics, customs compliance, procurement, carrier management, billing ops",
        "ui-design": "design systems, WCAG accessibility, UI feel, iOS icons, interface polish",
        "docs-content": "generating docx/pptx/pdf/xlsx, slides, posters, Manim videos, API docs",
        "writing-content": "prose writing — blogs, copy, marketing, SEO, cross-posting (X/LinkedIn/Threads)",
        "web-automation": "browser automation, scraping, crawling, web data extraction",
        "claude-workflow": "Claude Code tooling — hooks, slash commands, MCP, skills, GSD/SPARC, sessions, ECC",
        "swarm-memory": "multi-agent swarms, hive-mind, memory/AgentDB, neural training, orchestration",
        "github-devops": "GitHub PRs/issues, CI/CD, Docker, k8s, releases, deploys",
        "coding-eng": "writing/reviewing/refactoring/testing/debugging code, APIs, framework patterns",
        "other": "anything not covered by the shelves above",
    }
    for shelf, items in sorted(shelves.items()):
        items.sort(key=lambda x: x[0].lower())
        lines = [f"# Shelf: {shelf}", "",
                 f"_{use_when.get(shelf,'')}_  ·  {len(items)} skills", "",
                 "| Skill | What it does | Path (relative to ~/.claude) |",
                 "|-------|--------------|-------------------------------|"]
        for name, desc, rel in items:
            d = desc.replace("|", "\\|")
            lines.append(f"| `{name}` | {d} | `{rel}` |")
        with open(os.path.join(SHELF_DIR, f"{shelf}.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

    # Write tiny top-level INDEX.md
    idx = ["# Skill Library — Index (the Map)", "",
           f"**{total} entries** ({sum(e['kind'] == 'skill' for e in entries)} skills + {sum(e['kind'] == 'reference' for e in entries)} reference pages) on {len(shelves)} shelves. Books live on disk; this only points to them.",
           "",
           "## How to use (autonomous)",
           "1. Run `python search_skills.py \"<the task>\"` (searches meaning + words). Or match the task to a shelf below.",
           "2. Browsing: open `shelves/<shelf>.md` (only that one) to find the exact skill + path.",
           "3. `Read` that SKILL.md and follow it; run any bundled scripts by path.",
           "4. **If no shelf/skill fits → say: \"No skill in the library covers this — proceeding manually.\"**",
           "",
           "## Shelves",
           "| Shelf | Use when | Skills |",
           "|-------|----------|--------|"]
    for shelf, items in sorted(shelves.items(), key=lambda kv: -len(kv[1])):
        idx.append(f"| [`{shelf}`](shelves/{shelf}.md) | {use_when.get(shelf,'')} | {len(items)} |")
    with open(os.path.join(OUT, "INDEX.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(idx) + "\n")

    # Machine-readable catalog for the search index
    with open(os.path.join(OUT, "catalog.json"), "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False)

    print(f"Indexed {total} unique skills into {len(shelves)} shelves.")
    for shelf, items in sorted(shelves.items(), key=lambda kv: -len(kv[1])):
        print(f"  {shelf:18} {len(items)}")

if __name__ == "__main__":
    main()
