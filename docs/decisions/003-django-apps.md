---
aliases:
  - ADR-003
status: Accepted
date: 2027-01-01
---

# ADR-003 · Django application structure

**Sai accepted Option B on 1 January 2027** · [RFC-001 · D2](../RFC/Data%20Design.md) · [Issue #2](https://github.com/ARSaiPrasath/Pulse/issues/2) · [Decision index](index.md)

Pulse will use three Django apps in one codebase with one PostgreSQL database. Each app owns its models, migrations and tests.

| App | Responsibility | Models in the current proposal |
| --- | --- | --- |
| `pulse.tenancy` | Tenant identity and credentials | Organization, Project, APIKey |
| `pulse.notification_config` | Resolve the business intent and email configuration | Intent, EmailTemplate, ProviderConfig |
| `pulse.notifications` | Accept requests and track delivery work | Notification, Delivery, Attempt, Outbox |

Configuration depends on tenancy. Notifications depends on both. Keep dependencies one-way. The acceptance operation in notifications can persist Notification, Delivery and Outbox in a single transaction.

## Rationale

Editing a template and executing queued work have different lifecycles. If an order is accepted at 10:00 and the worker starts at 10:10, queue delay should not silently change the email. Configuration selects the template at acceptance. Execution preserves that selection across retries. The storage mechanism remains open.

One app would simplify migrations. Two apps would separate tenancy while keeping configuration and execution together. Sai chose three to make ownership explicit from the first migration, accepting the cost of coordinating cross-app dependencies.

## Verification

Check that migrations apply in dependency order on a clean PostgreSQL database and Django discovers all three apps' tests. Review ownership enforcement under D3. [Corrections to pending deliveries](../notes/backlog.md#post-v1-template-corrections) are deferred.
