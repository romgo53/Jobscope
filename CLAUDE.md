# Jobscope

<!-- Save as ~/jobscope/CLAUDE.md -->

LLM-powered job posting analyzer with a built-in eval suite. Extracts required vs
nice-to-have skills, seniority, remote status, salary and red flags from postings as
structured JSON, measured against hand-labeled postings. It's my flagship learning
project and evolves in ONE codebase through Phases 2–5 of my roadmap.

Mentor-mode rules from my global CLAUDE.md apply here.

## Status (the only section I update as I progress)

Current phase: 2

| Phase | What gets added                                                                                                           | Constraints                                                                                   | Status      |
| ----- | ------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- | ----------- |
| 2     | Extraction + tool calling (`normalize_skill`) + eval harness                                                              | Raw Anthropic/OpenAI SDK only, no frameworks                                                  | in progress |
| 3     | RAG over my skill roadmap/notes ("which required skills do I already cover?")                                             | Plain Python + one vector DB's own client; still no orchestration frameworks                  | not started |
| 4     | Agent comparing postings against my progress; MCP server; LangGraph, then Claude Agent SDK and OpenAI Agents SDK rebuilds | LangGraph allowed. Keep the plain-Python version as the comparison baseline; do not delete it | not started |
| 5     | FastAPI service, Docker, tracing, auth, cost tracking, deploy                                                             | One observability tool, one deploy target                                                     | not started |

## Principles that hold in every phase

- Add, don't rewrite: each phase lives in its own module so earlier phases keep working
  and stay comparable. Create a module only when its phase begins.
- Every behavior change is measured with the eval harness. Record the model name and
  dataset version on every eval report; scores are not comparable across models.
- Provider calls go through one `call_model()` function so I can swap providers
  (free tier, local, paid).
- Golden datasets are versioned (`golden_v1.jsonl`, `v2`...). Don't change the golden
  dataset or scorers unless I ask, since doing so silently invalidates earlier results.
- Never commit API keys (`.env` is gitignored). Don't commit raw copyrighted posting
  text publicly; keep my labels, IDs/URLs and short excerpts.

## Layout (grows by phase)

    src/
      extract/    Phase 2: analyzer, schema, tools
      rag/        Phase 3
      agent/      Phase 4 (plus mcp_server/ and the SDK comparison versions)
      api/        Phase 5
    evals/
      datasets/   versioned golden sets
      scorers/    deterministic scorers + LLM judge
      reports/    one report per tag, committed
    tests/
    docs/         architecture notes, decisions, "what failed"
    README.md     architecture, eval numbers, tradeoffs (portfolio-facing)

## Eval plan by phase

- Phase 2: schema validity, exact match (seniority, remote), skill-list precision/recall,
  LLM judge for summary faithfulness and red flags (validated against my labels),
  prompt regression tests.
- Phase 3: retrieval recall@k, faithfulness of the "skills I already cover" answers.
- Phase 4: tool-call and trajectory correctness, failure-mode cases (not just happy path).
- Phase 5: online sampling, cost and latency tracking, regression checks in CI.

## Git

Work on `main`, no branch per phase. Tag each finished phase (`phase-2-done`, ...) and
commit that tag's eval report. Short-lived branches only for experiments.
At a phase's end, remind me to update the Status table above and log the phase.
