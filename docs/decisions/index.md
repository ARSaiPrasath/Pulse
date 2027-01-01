# Architecture decisions

[Dashboard](../README.md) · [Decision template](template.md)

| Record | Standing |
| --- | --- |
| [ADR-001 · V1 scope](001-v1-scope.md) | Confirmed boundary from the project handoff. Supersedes the original MVP proposal. |
| [ADR-002 · Internal and external identifiers](002-identifier-strategy.md) | Accepted on 26 December 2026. D1 uses bigint internally and a public UUID v4 for Notification. |
| [ADR-003 · Django application structure](003-django-apps.md) | Accepted on 1 January 2027. D2 separates tenancy, notification configuration and execution. |
| [ADR-004 · Database normalization](004-database-normalization.md) | Accepted on 1 January 2027. Require 3NF, prefer BCNF and obtain explicit architectural approval for exceptions below 3NF. |
| [ADR-005 · Configuration ownership](005-configuration-ownership.md) | D3.1 accepted on 1 January 2027. Combine service validation and two database functions. |
| [HLD v0.1](../hld.md) | Proposed design. See the source for diagrams and acceptance checks. |

## Still open

- **#2** · [RFC-001 · Data Design](../RFC/Data%20Design.md) has D3.2 and D4–D7 open. Next up is project-scoped idempotency. See the [review checklist](../notes/models.md).
- **#3 and #5** · Exact input normalization, response schemas and exposed error details.
- **#4 and #6** · Adapter error categories, claim and lease protocol, retry limits and backoff.
- **#7** · Selection of one real email provider.

Record material decisions with the issue, alternatives, rationale, reviewer and consequences. Keep proposals separate from accepted decisions. When a decision changes, link the old record to its replacement.
