# Architecture decisions

[Dashboard](../README.md) · [Decision template](template.md)

| Record | Standing |
| --- | --- |
| [ADR-001 · V1 scope](001-v1-scope.md) | Confirmed boundary from the project handoff. Supersedes the original MVP proposal. |
| [ADR-002 · Internal and external identifiers](002-identifier-strategy.md) | Accepted on 26 December 2026. D1 uses bigint internally and a public UUID v4 for Notification. |
| [HLD v0.1](../hld.md) | Proposed design. See the source for diagrams and acceptance checks. |

## Still open

- **#2** · [RFC-001 · Data Design](../RFC/Data%20Design.md) has six open decisions, D2–D7. Next up is Django app structure. See the [review checklist](../notes/models.md).
- **#3 and #5** · Exact input normalization, response schemas and exposed error details.
- **#4 and #6** · Adapter error categories, claim and lease protocol, retry limits and backoff.
- **#7** · Selection of one real email provider.

Record material decisions with the issue, alternatives, rationale, reviewer and consequences. Keep proposals separate from accepted decisions. When a decision changes, link the old record to its replacement.
