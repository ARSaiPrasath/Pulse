# ADR-001 · One email for one business intent

**V1 boundary confirmed in Sai's handoff** · Recorded 26 December 2026 · [Dashboard](../README.md)

The original vault proposed a broader MVP. This record replaces that proposal. The [HLD](../hld.md) still carries its own proposed status. Individual implementation decisions remain subject to review.

## Decision

An application submits a business event such as `ORDER_CONFIRMED`, one recipient and a payload. Pulse resolves the project's intent, renders a seeded email template and calls one configured provider through an adapter. The client can check the status and sanitized attempt history with its project key.

Start with one seeded organization, project, key and intent, plus shared template and provider configuration. Exercise the path with a local email sink and controlled failures. Then demonstrate the same contract with one real provider and a controlled inbox. The provider choice stays open until [#7](https://github.com/ARSaiPrasath/Pulse/issues/7).

## Why this slice

One delivery path lets us test durable acceptance, duplicate submissions, tenant isolation and interrupted sends before adding routing choices. An uncertain send may need investigation. Automatically sending again could give the recipient two emails.

## What changed from the old vault

| Earlier proposal | V1 boundary |
| --- | --- |
| Organization owns intents | Project owns intents and keys. Organization owns projects and shared resources. |
| A router creates delivery later | A single transaction saves notification, delivery and outbox at acceptance. |
| Delivery means one send attempt | A delivery tracks one recipient and channel. Each provider call has its own attempt. |
| SMTP required, SES optional, fallback under consideration | Start local, then select one real provider. No fallback. |
| Webhooks and a delivered state | Clients read status. Provider acceptance alone cannot prove inbox delivery. |

V1 excludes additional channels, routing or provider fallback, scheduling, priority queues, outbound status webhooks, UI, AI, billing and configuration CRUD. No commitment to implement those ideas later is implied.

See [delivery semantics](../notes/delivery.md) for the safety rules and [the decision index](index.md) for open questions.
