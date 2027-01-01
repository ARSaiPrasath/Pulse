# Issue 2 · Model review checklist

**In review** · [RFC-001 · Data Design](../RFC/Data%20Design.md) · [GitHub issue](https://github.com/ARSaiPrasath/Pulse/issues/2) · [Dashboard](../README.md)

Sai approved [D1 · Hybrid identifiers](../decisions/002-identifier-strategy.md) and [D2 · Three Django apps](../decisions/003-django-apps.md). [D3.1](../decisions/005-configuration-ownership.md) is accepted. Next, review D3.2 on project-scoped idempotency. D4–D7 remain open.

## Boundaries from the HLD and issue

| Concept | Invariant |
| --- | --- |
| Organization and Project | Each project belongs to one tenant. Shared configuration must stay inside that organization. |
| API key | Identifies one project. Persist a non-reversible verifier. Keep plaintext out of the database, fixtures, logs and Git. |
| Intent | Belongs to the project and resolves to valid seeded email template and provider configuration. |
| Notification | Belongs to its project and uses that project's intent. PostgreSQL enforces uniqueness of the project and idempotency key together. |
| Delivery and Attempt | One email delivery per V1 notification. Retries add attempts to that delivery. The initial delivery state is `PENDING`. |
| Outbox | Records dispatch work for the accepted delivery. The atomic write path belongs to #3. |

## Bring to the design review

1. Draw the relationships and cardinalities. Show how the design prevents a notification in project A from using project B's intent, even under the same organization.
2. Compare enforcement options for cross-table ownership, allowed states, uniqueness and deletion behavior. Identify which protections survive a direct database write.
3. Explain how a project key can be issued, located and verified safely. Decide how development seeding handles the one-time secret.
4. Propose migration order, the seed mechanism, and checks on clean PostgreSQL. Separate the minimal fields needed now from later claim and recovery decisions.

## Evidence to collect after approval

- [ ] Apply migrations on clean PostgreSQL. Check for pending migrations.
- [ ] Verify bigint keys and references, globally unique notification UUIDs and immutability of the public ID.
- [ ] Seed one organization, project, API key, `ORDER_CONFIRMED`, template and provider configuration. Verify a valid key, reject a wrong key and confirm no plaintext was stored.
- [ ] Assert state defaults and valid ownership. Reject invalid cross-project and cross-organization references, including shared configuration from another tenant.
- [ ] Reject duplicate notification idempotency keys within one project. Allow the same value in different projects.
- [ ] Run the README checks and report commands, results, gaps and manual reproduction steps.

Keep authentication endpoints, notification submission, workers, provider calls and configuration CRUD outside this ticket. See the [issue map](backlog.md).
