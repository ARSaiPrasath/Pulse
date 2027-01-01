# Pulse dashboard

**Handoff · 1 January 2027** · [Repository](https://github.com/ARSaiPrasath/Pulse) · [Issue map](notes/backlog.md) · [Working agreement](notes/workflow.md)

**[Issue #2](https://github.com/ARSaiPrasath/Pulse/issues/2) is in design review.** Sai accepted [D1 · Hybrid identifiers](decisions/002-identifier-strategy.md) and [D2 · Three Django apps](decisions/003-django-apps.md). Next, review D3 on tenant enforcement in [RFC-001](RFC/Data%20Design.md). D3–D7 and the estimate await review.

**Post-V1 reminder** · During the #7 retrospective or before introducing template editing, remind Sai to revisit [corrections to pending notifications](notes/backlog.md#post-v1-template-corrections).

[PR #10](https://github.com/ARSaiPrasath/Pulse/pull/10) combines the review workflow, the DRF 3.18.3 fix for #11 and a shared uv lockfile. Check CI and obtain merge approval before resuming D3. See the [review guide](PR%20Review.md).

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
