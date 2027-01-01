# Pulse issue map

[Dashboard](../README.md) · [Live issues](https://github.com/ARSaiPrasath/Pulse/issues) · Snapshot from 26 December 2026

| Issue | Depends on | Evidence for review |
| --- | --- | --- |
| [#1 · Bootstrap](https://github.com/ARSaiPrasath/Pulse/issues/1) | None | Merged via [#8](https://github.com/ARSaiPrasath/Pulse/pull/8). Compose readiness and smoke CI. |
| [#2 · Domain models](https://github.com/ARSaiPrasath/Pulse/issues/2) | #1 | Next. [Review checklist](models.md) covers clean migrations, seeds, ownership and uniqueness. |
| [#3 · Acceptance](https://github.com/ARSaiPrasath/Pulse/issues/3) | #2 | Authenticated atomic submission, rollback, concurrent replays and conflicts. |
| [#4 · Local send](https://github.com/ARSaiPrasath/Pulse/issues/4) | #3 | Relay and worker reach the local sink. Persist attempts and suppress accepted replays. |
| [#5 · Status](https://github.com/ARSaiPrasath/Pulse/issues/5) | #3, #4 | Project isolation and sanitized history across pending, accepted and failed states. |
| [#6 · Recovery](https://github.com/ARSaiPrasath/Pulse/issues/6) | #4, #5 | Fault injection covers broker loss, stale claims, bounded retries and uncertain calls. |
| [#7 · Real provider](https://github.com/ARSaiPrasath/Pulse/issues/7) | #5, #6 | Controlled inbox demo, offline tests and evidence for each HLD acceptance check. |

GitHub holds current status, estimates and dates. At this snapshot #2 was open and awaiting review of the design, with 3–4 focused hours estimated including tests. Its reviewable PR target was 26 December. Recheck timing with Sai before committing to a revised target. Issues #3–#7 were open in the backlog.

## Post-V1 template corrections

- [ ] Remind Sai at the #7 retrospective or when template editing first enters planning, whichever comes first. Discuss whether administrators should be able to correct pending deliveries in bulk.

**Scenario** · An administrator corrects a support number while 200,000 emails are queued. By default each delivery keeps the template selected at acceptance, including on retry. A future explicit correction could select a new version for eligible unsent deliveries.

**Design to explore** · Keep the version assigned to each delivery and the history of corrections in PostgreSQL. Redis could cache immutable template content by organization, template and version. On a miss, reload that exact version. A cache refresh alone cannot establish which version a worker used.

Define the cutoff for concurrent worker claims, payload compatibility, audit history and how to handle previously attempted work. Never trigger a resend of a possibly accepted email. Compare bulk update costs and cache benefits under backlog load before choosing an implementation. See [ADR-003](../decisions/003-django-apps.md).
