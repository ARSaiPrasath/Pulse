---
aliases:
  - ADR-002
status: Accepted
date: 2026-12-26
---

# ADR-002 · Internal and external identifier strategy

**Accepted by Sai on 26 December 2026** · [RFC-001 · D1](../RFC/Data%20Design.md) · [Issue #2](https://github.com/ARSaiPrasath/Pulse/issues/2) · [Decision index](index.md)

## Decision

Use a hybrid strategy. PostgreSQL assigns an internal integer key to every row. Pulse gives each notification a separate, stable UUID for clients.

| Where | Identifier | Rule |
| --- | --- | --- |
| All ten domain models | `id` | Django `BigAutoField` primary key. Internal foreign keys reference this bigint. |
| Notification API | `Notification.public_id` | Generate a UUID v4 once. Require a value, enforce global uniqueness and keep it immutable. Use it in responses and status URLs. |
| API key lookup | `APIKey.public_id` | Identifies a credential for verification. D4 will settle secret verification. |
| Intent selection | `Intent.code` | Resolve the business code within the authenticated project. |

Keep internal primary keys out of API responses. Add public IDs to other resources only when clients need to address them individually.

## Why this fits Pulse

Notification is the only V1 resource that clients retrieve by ID. PostgreSQL already allocates keys for the entire system. Integer references keep the keys in Delivery, Attempt and Outbox compact as work accumulates. The cost is a second identifier and a unique index on Notification. Code at the API boundary must consistently select the public field.

The original RFC proposed UUID v4 throughout. That would give every row one identifier and allow generation before insertion. UUID v7 would also improve insertion locality over random UUIDs. Neither benefit justified wider internal keys for this workload. Exposing sequential integers alone would couple public URLs to database keys and make neighboring IDs predictable.

## Example and verification

Suppose a notification has internal `id = 10482`. The delivery stores `notification_id = 10482`. A client sees only the corresponding UUID, for example `550e8400-e29b-41d4-a716-446655440000`.

| Ticket | Evidence to collect |
| --- | --- |
| [#2](https://github.com/ARSaiPrasath/Pulse/issues/2) | Verify bigint relationships, UUID v4 generation, rejection of duplicate or missing public IDs and stability across updates. |
| [#3](https://github.com/ARSaiPrasath/Pulse/issues/3) | Verify that initial acceptance and an identical replay return the same public UUID. The client's idempotency key remains separate. |
| [#5](https://github.com/ARSaiPrasath/Pulse/issues/5) | Resolve status by authenticated project and public UUID together. Reject another project's lookup even with a valid UUID. Check that responses expose no internal IDs. |

Revisit this choice if independent databases must allocate and merge records. This decision covers D1 only. Implementation remains pending review of the rest of [RFC-001](../RFC/Data%20Design.md).
