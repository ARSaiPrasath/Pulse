---
aliases:
  - ADR-005
status: Accepted
date: 2027-01-01
---

# ADR-005 · Configuration ownership and tenant isolation

**D3.1 accepted by Sai on 1 January 2027** · [Data design](../RFC/Data%20Design.md) · [Normalization](004-database-normalization.md) · [Issue #2](https://github.com/ARSaiPrasath/Pulse/issues/2) · [Index](index.md)

## Decision

Django services authorize the operation, scope lookups to the caller, check ownership and return actionable errors. Use ordinary foreign keys, uniqueness and non-null constraints first. Reserve triggers for critical invariants those constraints cannot express. Business workflows stay in Django.

Intent derives its organization through Project. Projects in one organization may share templates and providers. No 3NF exception is needed.

| PostgreSQL function | When it runs | Guarantee |
| --- | --- | --- |
| `validate_intent_organization()` | Before Intent insert or update of project, template or provider references | Reject unless the referenced project, template and provider belong to the same organization. |
| `reject_ownership_change()` | Before update, only when the protected value actually changes (`OLD … IS DISTINCT FROM NEW …`) | Reject reassignment even through bulk updates or direct SQL. |

Register the shared guard on `Project.organization_id`, `EmailTemplate.organization_id`, `ProviderConfig.organization_id`, `APIKey.project_id` and `Intent.project_id`. That gives six registrations across two functions. Normal operations cannot transfer ownership. Any exceptional transfer requires a separately reviewed migration.

## Trade-offs

Column grants can block a normal Django save that includes an unchanged owner and require grant maintenance as editable columns change. The shared guard compares values and works with ordinary saves. A save override alone misses bulk writes. Explicit `update_fields` remains useful. Separate runtime and migration privileges are a deployment concern. These triggers do not authorize reads or prevent privileged schema changes.

## Verification before implementation is considered complete

Test shared configuration inside an organization, foreign templates and providers on insert and update, and attempts to reassign each protected owner through direct SQL and bulk writes. Verify normal edits with unchanged owners, including a full Django save. Exercise concurrent configuration and reassignment attempts. Apply, reverse and reapply PostgreSQL migrations, dropping registrations before their functions on rollback.

D3.2 remains open for Notification ownership and project-scoped idempotency.
