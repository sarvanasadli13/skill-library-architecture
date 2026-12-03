<p align="center">
  <img src="docs/banner.png" alt="Skill Library Architecture: which skill fits this task, and what if none does?" width="100%">
</p>

<p align="center">
  <strong>An offline skill library for AI agents.</strong><br>
  Keeps skills on disk, outside the session, and finds the right one only when a task needs it.
</p>

<p align="center">
  <img alt="tests" src="https://img.shields.io/badge/tests-40%20passing-2ea44f">
  <img alt="python" src="https://img.shields.io/badge/python-3.11-3776AB">
  <img alt="search" src="https://img.shields.io/badge/search-meaning%20%2B%20words-41CD52">
  <img alt="server" src="https://img.shields.io/badge/server-none-8A2BE2">
  <img alt="licence" src="https://img.shields.io/badge/licence-MIT-blue">
</p>

---

AI agents can follow *skills*: instruction files called `SKILL.md`. Claude Code lists
its installed skills in every session. With hundreds of them, the list gets long and
the wrong skill is easily picked.

Skill Library Architecture keeps the skills on disk and answers one question:

> *"Which skill fits this task, and what if none does?"*

It is **a search tool, not a judge**. The score only ranks. The agent still has to read
the skill and decide.

---

## Status — read this before the screenshots

This is an honest project, so the limits come first.

| | |
|---|---|
| Test size | **60 questions** plus 10 with no fitting skill, all written by one person |
| Right skill missing from the top 3 | **6 of 30** held-out questions |
| Wrongly says "nothing fits" | **2 of 30** held-out questions |
| Other languages | **not tested.** The meaning model is made for English |
| Other computers | **not tested.** Built and tested on Windows 11 with Python 3.11 |
| Safety check | **patterns only.** It reads each skill's main file, not its scripts |
| Logbook | **new.** There are no real-use numbers yet |

What did work, on the 30 held-out questions:

| | Earlier version (TF-IDF, short descriptions) | This version |
|---|---|---|
| Right skill first | 37% | **70%** |
| Right skill in the top 3 | 43% | **80%** |
| Right skill in the top 8 | 43% | **97%** |
| 10 tasks with no fitting skill, wrongly accepted | 5 | **0** |

**Read these with care.** The other 30 questions, and 5 of the 10 no-fit tasks, were
used to choose the settings. After that, duplicates were removed and a tie bug was
fixed; the held-out numbers stayed the same. They were measured on one library (1,866
entries: 1,591 skills and 275 reference pages) and will differ on yours.

### This is v0.1.0, and development continues

Planned next, roughly in order:

| | |
|---|---|
| **Use the logbook** | Collect real results before changing the ranking |
| **More test questions** | Written by people other than the author |
| **Other systems** | Test on macOS and Linux |
| **Faster start** | A search takes about 3 seconds, mostly loading the model |
| **Other languages** | Try a multilingual model and measure it |

Releases are published under
[Releases](https://github.com/sarvanasadli13/skill-library-architecture/releases).

---

## What it can do

### Search — by meaning and by words

Describe the task in plain words. It finds skills that use different wording, because
it compares meaning as well as words.

![Search](docs/screenshots/01-search.png)

### Say no — "nothing fits"

When no skill is close to the task, it says so, so the agent does not force a bad match.
It still lists its best guesses.

![Nothing fits](docs/screenshots/02-nothing-fits.png)

### Refresh — one command

Restores skills that a plugin update removed, rebuilds the catalog and the index, and
checks the result. Only new or changed skills are read again.

![Refresh](docs/screenshots/03-refresh.png)

*Real output; the safety notes and look-alike list are left out of this picture.*

### Measure — a benchmark you can rerun

![Benchmark](docs/screenshots/04-benchmark.png)

### And underneath

| Part | What it does |
|---|---|
| `build_catalog.py` | Finds every `SKILL.md`, sorts skills onto topic shelves, leaves out duplicate copies |
| `build_index.py` | Builds the word index and the meaning index |
| `search_skills.py` | Searches, ranks, and says when nothing fits |
| `check_library.py` | Finds broken links, empty descriptions, risky text and look-alikes. Changes nothing |
| `skill_log.py` | Local logbook: which skills helped, and which searches found nothing |
| `restore_books.py` | Copies back skills that a plugin update removed |
| `refresh.py` | One command: restore, catalog, index, check |
| `setup_model.py` | Downloads the meaning model once |

---

## How it works

![Architecture](docs/architecture.png)

### Two searches, one list

- **Words** — BM25 over the name, the description and the first 6,000 characters of the text
- **Meaning** — cosine similarity with `BAAI/bge-small-en-v1.5` (384 numbers per text), once
  for the description and once for the start of the skill's text
- **Together** — the three rankings are joined with reciprocal rank fusion. Meaning counts
  fully, words count half

### When nothing fits

If the closest description scores below **0.59**, the answer is "nothing fits". Between
0.59 and 0.66 it is "weak match". The 0.59 was chosen on the tuning questions only.

### Without the model

If the meaning model is missing, search falls back to words and says so.

---

## The rules it holds itself to

1. **The score never decides.** Every result list says so.
2. **A half-empty scan never overwrites a good catalog.** If more than 20% of the entries
   are suddenly missing, it stops and writes nothing.
3. **Hidden duplicates stay on disk.** Only the catalog skips them.
4. **Search never downloads anything.** Only `setup_model.py` does.
5. **The logbook stays local,** and a wrong skill name or result is refused.
6. **The health check only reads.** It changes nothing.

Rules 2, 3 and 5, the word-only fallback and the description reader are covered by
automated tests.

---

## Requirements

| | |
|---|---|
| **Python** | 3.11 (tested) |
| **OS** | Windows 11 (tested) |
| **Disk** | About 65 MB for the meaning model |
| **GPU** | None. The model runs on the CPU through ONNX |
| **Network** | Once, to install the packages and download the model |

| Package | For |
|---|---|
| `fastembed` | Meaning search |
| `numpy` | Numbers |
| `pytest` | Running the tests (optional) |

---

## Try it

```bash
git clone https://github.com/sarvanasadli13/skill-library-architecture ~/.claude/skill-library
cd ~/.claude/skill-library
pip install -r requirements.txt
python setup_model.py      # downloads the meaning model once (about 65 MB)
```

**First with the two example skills,** without touching your own:

```bash
SKILL_LIBRARY_ROOT=examples python refresh.py
SKILL_LIBRARY_ROOT=examples python search_skills.py "private network at my house"
```

In PowerShell, run `$env:SKILL_LIBRARY_ROOT="examples"` first, and
`Remove-Item Env:SKILL_LIBRARY_ROOT` afterwards.

**Then with your own skills:**

```bash
python refresh.py
python search_skills.py "what you want to do"
```

It indexes `~/.claude/skills`, `~/.claude/commands`, `~/.claude/plugins/cache` and
`~/.claude/skill-library/books`. Put skills you want to keep, but not list in every
session, into `books`.

**Tell the agent about it** in `~/.claude/CLAUDE.md`:

```markdown
## Skill library
1. Run `python ~/.claude/skill-library/search_skills.py "<the task>"`.
2. Judge the results yourself; the score only ranks.
3. Read the chosen SKILL.md (paths are relative to ~/.claude) and follow it.
4. If nothing fits, say: "No skill in the library covers this" and continue without one.
5. Afterwards: `python ~/.claude/skill-library/skill_log.py report "<skill>" worked|failed|unused "note"`
```

**Run the tests:**

```bash
python -m pytest -q        # 40 passing
python tests/bench.py      # needs your own questions, see tests/bench_queries.py
```

The shelf rules (`GENRES` in `build_catalog.py`) are keyword lists made for one
collection. Change them for yours.

---

## About

### What it replaces

| |
|---|
| A long skill list in every session |
| Guessing a skill by its name |
| Copies of the same skill under two names |
| Links that break when a plugin updates |
| Not knowing which skills ever helped |

### The workflow

| Step | |
|---|---|
| 1 | Describe the task |
| 2 | Search by meaning and words |
| 3 | Read the ranked list, or "nothing fits" |
| 4 | Agent picks one skill, or none |
| 5 | Read that one `SKILL.md` and follow it |
| 6 | Log whether it helped |

### Safety and responsibility

> **Skills are instructions that an AI agent may follow, and some contain commands. Read
> a skill before you use it. The safety check finds known patterns only and is not a
> guarantee.**

### Related work

The idea of searching skills on demand is not new. These projects were studied while
building this version:
[claude-skills-mcp](https://github.com/K-Dense-AI/claude-skills-mcp),
[SkillPort](https://github.com/gotalab/skillport),
[skill-depot](https://github.com/Ruhal-Doshi/skill-depot),
[meta_skill](https://github.com/Dicklesworthstone/meta_skill),
[the-librarian](https://github.com/aka-kika/the-librarian),
[skill-router](https://github.com/sorcerai/skill-router),
[agentic-skill-router](https://github.com/legendtkl/agentic-skill-router),
[claude-skill-rag](https://github.com/za3ter123/claude-skill-rag),
[claude-skill-lazy-loader](https://github.com/fbpuff/claude-skill-lazy-loader) and
[travisjneuman/.claude](https://github.com/travisjneuman/.claude).

The logbook with a "wrong for this job" result, the refusal to overwrite a good index
with a half-empty one, and the "nothing fits" answer follow ideas from the-librarian.

### Creator

**Skill Library Architecture was conceived, created and directed by Sarvan Asadli.**

> **Sarvan Asadli**
> M.Sc. Electrical Engineering & Information Technology
> Avionics Engineer (B.Sc. Honours)
> AI & LLM Systems
> RDMA, GPU-to-GPU & FPGA Research

### AI systems used during development

| System | For |
|---|---|
| **Claude Code** (Claude Opus 5.5) | Wrote most of the code, tests and documentation of this version |
| **BAAI/bge-small-en-v1.5** | The meaning model; the only model the tool itself runs |

This is an independent project. The use of these AI systems does not imply sponsorship or
endorsement by their developers.

---

## Data and licences

The source is MIT ([`LICENSE`](LICENSE)). [`NOTICE.md`](NOTICE.md) says what that does
**not** cover, and [`THIRD_PARTY.md`](THIRD_PARTY.md) lists borrowed parts.

| Source | Used for | Licence |
|---|---|---|
| [skill-router](https://github.com/sorcerai/skill-router) | Some safety patterns, adapted | MIT |
| [bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5) | Meaning model, downloaded separately | MIT |
| [fastembed](https://github.com/qdrant/fastembed) | Runs the meaning model | Apache-2.0 |

**No third-party skills are included in this repository.** The two example skills were
written for it.
