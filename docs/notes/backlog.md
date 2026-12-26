# V1 issue map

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
