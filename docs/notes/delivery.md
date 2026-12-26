# From intent to outcome

[Dashboard](../README.md) · [HLD and state diagram](../hld.md) · [V1 boundary](../decisions/001-v1-scope.md)

These are target behaviors. The bootstrap implements only readiness.

## What a client can rely on

1. **Submit** via the proposed `POST /notifications` with a project key, an idempotency key, intent, one recipient and payload. Resolve the project from authentication. Invalid requests create no work.
2. **Accept** by committing Notification, Delivery and Outbox together in PostgreSQL. Only then return `202` and the notification ID.
3. **Replay** the same normalized request and key in that project to get the original ID, including after a lost response or concurrent submission. Changed content with that key gets `409`. Another project has its own namespace.
4. **Inspect** via the proposed `GET /notifications/{id}`. Only the owning project can read the current state and sanitized attempt history.

## How the worker decides whether it is safe to send

PostgreSQL holds the durable work. A relay publishes delivery IDs through Redis/Celery. The worker claims a delivery atomically, renders the email and persists an attempt-start marker before invoking the adapter. Keep the external call outside the database transaction.

| Evidence at recovery | Action |
| --- | --- |
| Broker lost a task or relay stopped | Revisit due database work even if previously queued. Republish eligible work. |
| Another worker holds a valid claim or delivery already succeeded | Skip the duplicate. Prevent stale workers from overwriting newer results. |
| Claim expired and no provider call could have started | Return to `PENDING` for safe recovery. |
| Provider confirmed acceptance | Record `PROVIDER_ACCEPTED` and a reference if available. Inbox arrival requires separate observation. |
| Transient failure with confirmed non-acceptance | Persist `RETRY_PENDING` and a bounded backoff schedule. Create a fresh attempt on retry. |
| Permanent failure or exhausted budget | Stop at `FAILED`. |
| Timeout, disconnect or interrupted call with possible acceptance | Stop at `OUTCOME_UNKNOWN`. Never automatically resend on uncertainty. |

**Example** · A worker sends an order confirmation and crashes before saving the provider response. A second worker sees an expired claim and a started attempt. The database cannot prove that the first email was rejected. Treating that as a safe retry risks a duplicate.

## Evidence and limits

Correlate notification, delivery and attempt IDs with timing, states and sanitized error categories. Keep credentials, addresses, message bodies and raw provider responses out of logs. Observe outbox age, queue lag, retry and failure counts, unknown outcomes and API latency. Numerical targets need baselines. V1 makes no exactly-once external delivery guarantee.
