# Study log

[Dashboard](../README.md) · [Original learning goals](learning-goals.md) · [Decision template](../decisions/template.md)

## 26 December 2026 · Reconcile the original design with V1

The earlier notes used “delivery” for a provider call. In V1 the delivery is the work for one recipient and channel. Attempts preserve the history of calls. For example, one known temporary rejection followed by acceptance produces one notification, one delivery and two attempts.

**Question for #2** · Which ownership errors can PostgreSQL reject if a caller bypasses Django validation? Bring a cross-project example and a cross-organization example to the review.

## 26 December 2026 · Which identifiers cross the API boundary?

Only Notification needs a client-facing resource ID in V1. A delivery can reference an integer key internally while the client receives a stable UUID for status checks. The project still determines who may read the row. [ADR-002](../decisions/002-identifier-strategy.md) records why Sai chose this split.

## Future entries

Record the date, problem, options, reasoning, evidence and one unresolved question. Link the issue or decision so another session can pick it up.
