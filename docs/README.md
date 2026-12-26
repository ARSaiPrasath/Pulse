# Pulse dashboard

**Handoff · 26 December 2026** · [Repository](https://github.com/ARSaiPrasath/Pulse) · [Issue map](notes/backlog.md) · [Working agreement](notes/workflow.md)

**[Issue #2 · Core tenant and notification models](https://github.com/ARSaiPrasath/Pulse/issues/2) is in design review.** Sai accepted [D1 · Hybrid identifiers](decisions/002-identifier-strategy.md). Next, review D2 in [RFC-001 · Data Design](RFC/Data%20Design.md) and decide whether to use one Django app or several. D2–D7 and the revised estimate remain open. Implementation has not started.

## What exists today

[#1](https://github.com/ARSaiPrasath/Pulse/issues/1) merged in [PR #8](https://github.com/ARSaiPrasath/Pulse/pull/8) on 22 December at [bb24cae](https://github.com/ARSaiPrasath/Pulse/commit/bb24cae1a6a40fecba3e6cab00c69c072d007060). [Bootstrap CI passed](https://github.com/ARSaiPrasath/Pulse/actions/runs/51053614617). Django/DRF, PostgreSQL and Redis run locally via Compose. The only endpoint is `GET /health/`. Domain models, notification endpoints, the outbox relay, Celery worker and email adapters are still ahead.

## Where to look

| Question | Read |
| --- | --- |
| What are we building and what did we drop? | [ADR-001 · V1 scope](decisions/001-v1-scope.md) |
| How does a request survive a crash? | [Reliability and API notes](notes/delivery.md) and [HLD v0.1](hld.md) |
| How do the models fit together? | [RFC-001 · Data Design](RFC/Data%20Design.md) and [review checklist](notes/models.md) |
| What comes after #2? | [Issue dependencies](notes/backlog.md) |
| How do we track decisions and learning? | [Decision index](decisions/index.md) and [study log](notes/study.md) |

## Using this vault on another machine

Check out the branch containing these notes. In Obsidian, choose **Open folder as vault**, select **docs** and open **README**. The same relative links work on GitHub. The HLD lives here once, alongside the notes. No community plugin is required.

Git carries the Markdown files between machines. Pull before editing, then review, commit and push changes on the working branch. Local Obsidian settings and trash stay out of Git. Use the repository's root README for setup and checks.
