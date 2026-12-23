# Professor Strix

A realistic academic peer-review simulation skill for researchers to uncover flaws, gaps, and scope mismatches **before** submitting a manuscript to a real journal or special issue call for papers.

![Professor Strix expressions](assets/all-expressions.png)

**Professor Strix** gives the editor a friendly face in conversation (six expressions matched to each editorial stage), while keeping the actual review as rigorous and unsweetened as a top-tier journal: editorial screening with real desk rejects, two independent reviewers with complementary lenses, a third tie-breaking reviewer only when needed, a structured decision letter, and multi-round revisions with point-by-point response letters.

**Works in any language:** Talk to Professor Strix in whatever language you prefer (English, Portuguese, Spanish, French, etc.). Review reports and decision letters are written in the **target journal's language** (or your manuscript's language if the journal is multilingual).

## How it works

1. **Submission:** Provide your manuscript (`.docx` or `.pdf`), the target journal name, and whether you are targeting a **regular issue** or a **special issue call for papers** (with the CFP link).
2. **Official journal & CFP profile:** The editorial office checks aims, scope, author guidelines, recent published articles, and deadlines from official sources.
3. **Editorial screening (Professor Strix):** Evaluates scope fit, contribution, fatal design flaws, and formatting/ethics/AI policies.
   - **Desk reject:** Stops immediately with a formal letter explaining why and recommending better-fitting journals (or the regular issue, if a CFP fit failed). A desk-rejected paper **never** goes to reviewers.
   - **Sent to review:** Defines tailored reviewer expertise for that specific manuscript.
4. **Independent peer review:**
   - **Reviewer 1 (Methods & Analysis):** Research design, data, statistical/analytical rigor, numerical consistency, and study-type standards (quantitative, qualitative, mixed methods, literature review, methodological/artifact paper, or conceptual/theoretical).
   - **Reviewer 2 (Theory, Literature & Contribution):** Research gap, theoretical work, conceptual rigor, CFP fit, and real literature/citation verification (via Consensus MCP or web search).
   - Reviewers never see each other's reports. For double-blind journals, manuscripts are anonymized before review.
5. **Reviewer 3 (optional):** Called only if Reviewers 1 and 2 diverge sharply, contradict each other on a decisive point, or flag a technical gap outside their expertise.
6. **Decision letter:** The editor reads the reports and confidential comments, verifies key claims directly against the manuscript, and issues a decision letter separating mandatory changes from optional suggestions.
7. **You control the next step:** Open Round 2 with a revised draft and response letter, switch journals (starting fresh with no leaked history), or close the submission.

## Multi-model roles

To reduce shared model blind spots, each role is designed to run on a distinct AI model when your environment supports multi-provider orchestration (such as T3 Code):

| Role | Focus | Suggested model |
|---|---|---|
| Editor (Professor Strix) | Scope, screening, and final decision | Claude |
| Reviewer 1 | Methods and analysis | GPT |
| Reviewer 2 | Theory, literature, and contribution | Gemini |
| Reviewer 3 (if needed) | Tie-breaker / specialist question | Grok |

> If you prefer a single provider (for example, when working with confidential or partner data) or don't have all providers configured, the skill asks before running and invokes each role as an isolated subagent on your available provider.

## Installation

### Via `skills` CLI (recommended)

```bash
npx skills add deaballe/professor-strix
```

### Manual installation (Claude Code, Gemini / Antigravity, Codex, Cursor)

Clone the repository into your global skills directory and symlink it for the agents you use:

```bash
git clone https://github.com/deaballe/professor-strix.git ~/.agents/skills/professor-strix

# Claude Code
mkdir -p ~/.claude/skills
ln -sfn ~/.agents/skills/professor-strix ~/.claude/skills/professor-strix

# Gemini / Antigravity
mkdir -p ~/.gemini/config/skills
ln -sfn ~/.agents/skills/professor-strix ~/.gemini/config/skills/professor-strix

# Codex
mkdir -p ~/.codex/skills
ln -sfn ~/.agents/skills/professor-strix ~/.codex/skills/professor-strix

# Cursor
mkdir -p ~/.cursor/skills
ln -sfn ~/.agents/skills/professor-strix ~/.cursor/skills/professor-strix
```

## Usage examples

Open a new thread in any directory and ask in your preferred language:

> Call Professor Strix to submit this manuscript to *[Journal Name]* (regular issue).

Or for a special issue call for papers:

> Professor Strix, I want to submit this paper to the special issue of *[Journal Name]*: *[CFP URL]*.

To check status or submit a revision round:

> Professor Strix, what is the status of my submission?
> Professor Strix, here is the revised manuscript and point-by-point response letter for Round 2.

## Repository structure

```text
professor-strix/
├── SKILL.md       # Full peer-review workflow and orchestration rules
├── agents/        # Editor and Reviewer 1, 2, and 3 role instructions
├── criteria/      # General review standards, study-type criteria, and search rules
├── templates/     # Decision letter, review, response letter, history, journal & CFP profiles
├── scripts/       # Zero-dependency .docx and .pdf (macOS) manuscript converter
└── assets/        # Professor Strix illustrations (one per editorial state)
```

## Notes & caveats

- **Manuscript converter:** `scripts/convert.py` converts `.docx` files with pure Python 3 on any OS; `.pdf` text + per-page image extraction uses macOS `PDFKit`.
- **Literature verification:** Works best with the [Consensus](https://consensus.app/) MCP server connected, with automatic fallback to web search. Manuscript excerpts are never sent to external search queries — only topic keywords.
- **AI disclosure:** If you use simulated peer-review feedback to revise a paper for a real journal, check the publisher's AI disclosure policy.
- **Simulation limits:** Simulated reviews help catch avoidable weaknesses early, but cannot predict or guarantee a real journal's decision.
