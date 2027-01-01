---
aliases:
  - ADR-004
status: Accepted
date: 2027-01-01
---

# ADR-004 · Database normalization

**Accepted by Sai on 1 January 2027** · [Issue #2](https://github.com/ARSaiPrasath/Pulse/issues/2) · [Decision index](index.md) · [Data design](../RFC/Data%20Design.md)

## Decision

Design Pulse's relational tables in at least third normal form (3NF). Prefer Boyce–Codd normal form (BCNF) wherever practical. Review all candidate keys and functional dependencies, including those implied by business rules.

Before implementing any exception below 3NF, record the dependency, alternatives, rationale, consistency safeguards and tests in an ADR and obtain Sai's explicit architectural approval. No exception has been granted. For a table meeting 3NF but falling short of BCNF, document why the stronger form is impractical.

This standard limits update anomalies while allowing us to retain a database-enforced business rule when strict BCNF would make enforcement harder. Strict 3NF alone would leave fewer incentives to examine dependencies between overlapping keys.

## Existing decisions

- [D1](002-identifier-strategy.md) stands. Both the internal bigint and the required unique notification UUID identify a whole row. Neither introduces a dependency on a non-key attribute.
- [D2](003-django-apps.md) stands. The three apps organize code and migrations. Normalization concerns dependencies within relations, regardless of which app owns them.

## D3 review

In the proposed Intent table, `project_id → organization_id` violates 3NF because many intents can share a project and organization is outside every candidate key. Derive the organization through Project by default. Retaining the repeated column requires an approved exception.

In Notification, `intent_id → project_id` violates BCNF because many notifications can share an intent. Under the proposed project-scoped uniqueness rule, `project_id` belongs to the candidate key `(project_id, idempotency_key)`, so this dependency satisfies 3NF. Evaluate whether a decomposition preserves project-wide uniqueness under concurrent writes.

[ADR-005](005-configuration-ownership.md) settled configuration ownership. Notification enforcement remains open under D3.2. Preserve both tenant integrity and project-scoped idempotency.
