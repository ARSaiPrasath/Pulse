# Pulse — High-level design (v0.1)

**Status:** Proposed for review. This describes the first end-to-end milestone, not the entire product or an implemented system.

## 1. Product and scope

Pulse is a notification orchestration service. An application requests a business intent (e.g. `ORDER_CONFIRMED`), not a provider-specific send. Pulse resolves the notification route, renders the template, invokes the configured delivery provider through an adapter, and tracks the result. Pulse actually initiates delivery; it is not itself an email or SMS provider.

For the first milestone:

- One seeded organization and project, project API key, intent, email template, recipient per request, and configured email provider.
- One selected provider per delivery. Start with a local email sink and failure simulation, then verify the same path with one real email provider and a controlled test inbox.
- Durable request acceptance, idempotency, background delivery, bounded retries, and a project-scoped status endpoint.
- No admin UI, multi-channel routing, provider fallback, scheduling, priority queues, outbound status webhooks, or AI in this slice.

## 2. Architecture

```mermaid
flowchart LR
    Client["Client application"]
    subgraph Pulse["Pulse · one Django codebase"]
        API["Django REST API<br/>Project auth + idempotency"]
        DB[("PostgreSQL<br/>Notification · Delivery · Attempt<br/>Transactional outbox")]
        Relay["Outbox relay<br/>Recovery"]
        Queue[("Redis broker<br/>Celery tasks")]
        Worker["Celery worker<br/>Claim · route · render"]
        Adapter["Email provider adapter"]
        API <-->|"Save / read status"| DB
        DB -->|"Pending work"| Relay
        Relay -->|"Publish delivery ID"| Queue
        Queue -->|"Consume task"| Worker
        Worker <-->|"Claim / record outcome"| DB
        Worker --> Adapter
    end
    Client <-->|"Submit intent / check status"| API
    Adapter <-->|"Send / result"| Provider["Email provider<br/>or local test sink"]
    Provider --> Recipient["Recipient"]
```

The API, relay and worker are separate processes using the same Django codebase. PostgreSQL is the system of record. Redis/Celery transports work, but it is not the only record of accepted requests. The worker owns execution, not routing policy configuration. There is no need for separate routing, template or provider microservices in V1.

## 3. Domain boundaries

| Concept | Responsibility |
| --- | --- |
| Organization | Tenant boundary; owns projects and shared resources, including templates. |
| Project | Application or service within an organization. Owns API keys and intents. |
| API key | Authenticates a project; store a non-reversible key verifier, never the plaintext key. |
| Notification intent | Business event mapped to a channel, template and provider configuration. |
| Notification | Durable accepted request, scoped to its project. Includes payload and idempotency key. |
| Delivery | One recipient and channel for a notification; tracks execution state. |
| Attempt | One provider call (or an uncertain interrupted call). A retry adds an attempt, not a new delivery. |
| Outbox entry | Durable dispatch record created transactionally with the accepted work. |

Resources must remain inside their owning organization/project's scope. The first slice uses seeded configuration rather than CRUD APIs. Template/provider configuration can evolve later without changing the client's business-intent contract.

## 4. Public API contract (proposed)

### Submit notification

`POST /notifications`

Example request (illustrative field names):

```http
Authorization: Bearer <project-api-key>
Idempotency-Key: order-123-confirmed
Content-Type: application/json
```

```json
{
  "intent": "ORDER_CONFIRMED",
  "recipient": {"email": "customer@example.com"},
  "payload": {"order_id": "123"}
}
```

- Authenticate and resolve the project from the key, validate the intent and payload, and resolve or record the selected route. Persist the notification, its work record (delivery), and outbox entry in a single database transaction.
- Return `202 Accepted` with a notification ID after the transaction commits. Acceptance means Pulse durably recorded the request, not that the recipient received it.
- Enforce uniqueness of the idempotency key within the project in PostgreSQL. Repeating a key with the same normalized request returns the original notification ID; a different request with that key returns `409 Conflict`. Concurrent duplicates must obey the same rule.
- Reject invalid requests without accepting delivery work.

### Read status

`GET /notifications/{id}`

Returns the notification's status, delivery state and attempt history to its owning project. A caller from another project must not be able to read it. Provider responses should be sanitized before exposure. The exact response schema is a V1 implementation-planning decision.

## 5. End-to-end flow

```mermaid
sequenceDiagram
    participant C as Client
    participant A as DRF API
    participant D as PostgreSQL
    participant R as Outbox relay
    participant Q as Redis / Celery
    participant W as Worker
    participant P as Email provider
    C->>A: POST /notifications + idempotency key
    A->>D: Atomic save: notification, delivery, outbox
    D-->>A: Commit
    A-->>C: 202 + notification ID
    R->>D: Read due dispatch work
    R->>Q: Publish task
    W->>Q: Consume task
    W->>D: Atomically claim delivery and persist attempt
    W->>P: Send rendered email
    P-->>W: Accepted, failure, or unknown outcome
    W->>D: Persist result and any retry schedule
    C->>A: GET /notifications/{id}
    A->>D: Read project-scoped state
    A-->>C: Status + attempt history
```

## 6. Reliability and failure model

V1 targets durable acceptance and safe recovery, not exactly-once external email delivery.

| Situation | Behavior |
| --- | --- |
| API crash before transaction commit | No accepted work; client can retry with its idempotency key. |
| API crash after commit before response | Client replay returns the original notification ID. |
| Relay crash before publication | Pending outbox work is retried. |
| Relay crash after publication before marking dispatch | A duplicate task is possible; worker claims prevent a second active send. |
| Queue loses a task or worker crashes before starting a provider call | Recovery republishes eligible durable work. A completed or already claimed delivery must not be sent again by a replay. |
| Provider explicitly accepts request | Record `PROVIDER_ACCEPTED` and provider reference when available. This does not establish inbox delivery. |
| Known transient failure with confirmed non-acceptance | Persist attempt and schedule a bounded backoff retry. |
| Permanent failure or exhausted retries | Record terminal `FAILED` state. |
| Provider timeout/disconnect or worker crash during/after a possibly initiated call before result is committed | Record `OUTCOME_UNKNOWN`; do not blindly retry. |

Delivery lifecycle:

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> PROCESSING: Claim
    PROCESSING --> PROVIDER_ACCEPTED: Provider accepts
    PROCESSING --> RETRY_PENDING: Known retryable failure
    RETRY_PENDING --> PROCESSING: Backoff elapsed
    PROCESSING --> FAILED: Permanent failure / retry limit
    PROCESSING --> OUTCOME_UNKNOWN: Acceptance cannot be determined
    PROCESSING --> PENDING: Expired claim, provably no call started
    PROVIDER_ACCEPTED --> [*]
    FAILED --> [*]
    OUTCOME_UNKNOWN --> [*]
```

Use atomic claims and a durable attempt-start marker before invoking the adapter; never hold a database transaction open during an external provider call. If recovery finds an expired claim with a possibly initiated send, treat it conservatively as unknown. A stale worker must not overwrite a newer claim's outcome. The relay/recovery process must revisit due, eligible database work even if it was previously marked queued. A retry must be backed by a persisted schedule, not merely a broker timer.

The exact claim/lease protocol, retry limits, backoff, and adapter error classification are implementation details to settle during V1 planning. A provider with verified idempotency or reconciliation capabilities may enable stronger recovery in a later version.

## 7. Security and observability

- Scope every API and database lookup by the authenticated project; enforce organization boundaries for shared configuration.
- Keep provider credentials and API key secrets outside source control. Use synthetic recipients and payloads in fixtures.
- Record correlation IDs (notification, delivery, attempt), timestamps, state transitions, retry counts and sanitized error categories. Do not put recipient addresses, message bodies, credentials or raw provider responses in logs.
- Observe queue lag, pending outbox age, retry/failure counts, unknown outcomes and API latency. Define operational thresholds once baseline measurements exist.

## 8. Milestone acceptance criteria

These are target checks, not claims of tests already passed.

- [ ] Submit a valid `ORDER_CONFIRMED` intent; receive the identifier and see the email in a local test sink.
- [ ] Repeat an identical request, including concurrent retries, and get the same notification ID without creating another delivery. A changed request with the same key returns 409.
- [ ] Stop the relay after durable acceptance and restart it; the accepted work is recovered. Duplicate task replay does not resend an already provider-accepted delivery.
- [ ] Simulate a known transient provider failure; the delivery retries with a new attempt and visible history, within bounded limits.
- [ ] Simulate ambiguous provider acceptance and recovery of an interrupted send; show `OUTCOME_UNKNOWN` rather than an automatic duplicate send.
- [ ] Authenticate as a second project and confirm the original notification is inaccessible.
- [ ] Demonstrate the same adapter contract with one real email provider and a controlled test inbox.

## 9. Review checkpoint

Before implementation, agree on the V1 boundary and the conservative unknown-outcome policy. Then break the first slice into small, independently testable tasks with a definition of done for each. Choose exact API schemas, retry/claim parameters, and the initial real provider as part of that planning. Subsequent features should extend this design only after the first delivery path has been demonstrated.
