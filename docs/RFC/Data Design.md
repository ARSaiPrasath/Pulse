---
aliases:
  - RFC-001
  - Pulse data model
status: In review
created: 2026-12-26
---

# RFC-001 · Data Design

**In review** · [Issue #2](https://github.com/ARSaiPrasath/Pulse/issues/2) · [Dashboard](../README.md) · [Review checklist](../notes/models.md)

**D1, D2 and [D3.1](../decisions/005-configuration-ownership.md) accepted** · See [ADR-002](../decisions/002-identifier-strategy.md) and [ADR-003](../decisions/003-django-apps.md). D3.2 and D4–D7 and the revised effort estimate remain open. Implementation is pending approval.

## What the database must guarantee

Pulse accepts one business intent for one email recipient. PostgreSQL must keep each request inside its project, reject duplicate idempotency keys within that project and preserve the history of provider calls. A worker must be able to record uncertainty when it cannot establish whether a provider accepted an email.

For example, ShopEase has two projects, Storefront and Warehouse. Both can use the key `order-123`. Storefront can use an email template shared by ShopEase, but it cannot submit a notification against Warehouse's intent. If the first provider call receives a confirmed temporary rejection and the second succeeds, Storefront has **one notification, one delivery and two attempts**.

The [V1 scope](../decisions/001-v1-scope.md) and [HLD](../hld.md) define the product boundary. Issue #2 covers models, constraints, migrations, key handling, development seeds and PostgreSQL tests. Endpoints, dispatch, rendering, sending and recovery come later.

## Decisions for review

| ID | Choice and review status | Alternative and tradeoff |
| --- | --- | --- |
| D1 | **Accepted** · [Hybrid identifiers](../decisions/002-identifier-strategy.md). Use bigint keys internally and a public UUID v4 for Notification. | The original UUID v4 proposal used one ID per row. Hybrid IDs keep internal references smaller and require a separate unique index on Notification. |
| D2 | **Accepted** · [Three apps](../decisions/003-django-apps.md) under `pulse` named `tenancy`, `notification_config` and `notifications`. | One or two apps simplify migrations. Three give configuration and execution distinct ownership. |
| D3.1 | **Accepted** · [Configuration ownership](../decisions/005-configuration-ownership.md) | Django service validation, one organization check and one reusable ownership guard in PostgreSQL. |
| D3.2 | **Open** · Project-scoped notification ownership and idempotency | Compare the alternatives below under [ADR-004](../decisions/004-database-normalization.md). |
| D4 | Use a public lookup ID and Django's salted password hashers for the generated secret. | HMAC-SHA256 with a dedicated server secret reduces verification cost but adds secret storage and rotation work. Measure verification latency in #3. |
| D5 | Keep email templates and provider configurations in separate organization-owned tables. | A combined table saves a relationship but couples content changes to provider settings. |
| D6 | Use one delivery per notification and one reusable outbox row per delivery. Derive notification status from delivery. | Multiple deliveries and separate aggregate status require rules for reconciling outcomes. Revisit if the one-email boundary changes. |
| D7 | Seed development data with an explicit, repeatable management command. | A data migration for shared configuration would still require separate key provisioning and would install demo data during deployment. |

**Estimate under review** — Issue #2 budgets 3–4 focused hours including tests. The provisional 6–8 hour estimate includes trigger migrations and concurrency tests. Reassess after D3.2. The issue estimate and target have not been changed.

## Relationships

```mermaid
erDiagram
    ORGANIZATION ||--o{ PROJECT : owns
    ORGANIZATION ||--o{ EMAIL_TEMPLATE : shares
    ORGANIZATION ||--o{ PROVIDER_CONFIG : configures
    PROJECT ||--o{ API_KEY : issues
    PROJECT ||--o{ INTENT : defines
    PROJECT ||--o{ NOTIFICATION : owns
    EMAIL_TEMPLATE ||--o{ INTENT : serves
    PROVIDER_CONFIG ||--o{ INTENT : serves
    INTENT ||--o{ NOTIFICATION : identifies
    NOTIFICATION ||--o| DELIVERY : requires
    DELIVERY ||--o{ ATTEMPT : records
    DELIVERY ||--o| OUTBOX : dispatches
```

The diagram shows what the database can enforce with foreign keys. A unique child reference allows **zero or one** child. In [#3](https://github.com/ARSaiPrasath/Pulse/issues/3), the acceptance transaction must create Notification, Delivery and Outbox together. Every committed acceptance then has exactly one of each. Return `202` only after commit.

## Proposed fields and constraints

Every model uses a `BigAutoField` primary key named `id`. Internal foreign keys use bigint. Only Notification has a public resource UUID. The API key lookup ID identifies a credential.

Use `created_at` on all models except Attempt, which records `started_at`. Add `updated_at` to Organization, Project, EmailTemplate, ProviderConfig, Intent and Delivery. A question mark below means nullable. Protect referenced records from accidental deletion.

| Model | Fields beyond IDs and common timestamps | Unique within the indicated scope |
| --- | --- | --- |
| Organization | `name`, `slug` | `slug` globally |
| Project | `organization_id`, `name`, `slug` | `(organization_id, slug)` |
| APIKey | `project_id`, `public_id`, `secret_hash`, `name`, `revoked_at?` | `public_id` globally |
| EmailTemplate | `organization_id`, `code`, `subject`, `body` | `(organization_id, code)` |
| ProviderConfig | `organization_id`, `code`, `adapter_type`, `from_email` | `(organization_id, code)` |
| Intent | `project_id`, `code`, `email_template_id`, `provider_config_id` | `(project_id, code)` |
| Notification | `public_id` (immutable UUID v4), `project_id`, `intent_id`, `idempotency_key`, `payload` (JSON) | `public_id` globally and `(project_id, idempotency_key)` per project |
| Delivery | `notification_id`, `recipient_email`, `status` | `notification_id` |
| Attempt | `delivery_id`, `attempt_number`, `status`, `started_at`, `finished_at?`, `provider_reference?`, `error_code?` | `(delivery_id, attempt_number)` |
| Outbox | `delivery_id`, `available_at`, `published_at?` | `delivery_id` |

### Ownership across tables

**D3.1 accepted.** Resolve the organization through Project. Django services validate scoped references. PostgreSQL checks Intent configuration on insert and relevant updates. A shared guard rejects owner changes on Project, APIKey, EmailTemplate, ProviderConfig and Intent. See [ADR-005](../decisions/005-configuration-ownership.md) for protected columns and verification.

**D3.2 open.** The Notification fields above illustrate B. Require project-wide key uniqueness across intents, including concurrent submissions. Delivery, Attempt and Outbox inherit ownership through their parents.

| Candidate | Trade-off |
| --- | --- |
| A · Intent ID only | Uniqueness on intent and key allows duplicates across intents in one project. |
| B · Project ID and intent ID | Reference Intent via a unique pair `(project_id, id)` and enforce unique `(project_id, idempotency_key)` on Notification. Keeps D1 and ordinary ORM relationships. Meets 3NF for this dependency but falls short of BCNF because intent determines project. |
| C · Project ID and intent code | Reference the existing unique pair `(project_id, code)`. Removes the identified BCNF issue. Requires a D1 amendment, code stability and explicit composite lookups. |
| D · Separate idempotency record | Supports independent retention but adds a write and requires enforcing project agreement with the intent. |

These constraints prevent inconsistent relationships. The API still has to scope every read and write to the authenticated project. A consistent row can still belong to someone else.

### Idempotency and keys

- Reject null or empty notification idempotency keys. Enforce uniqueness in PostgreSQL so concurrent inserts cannot both succeed. In #3 compare the intent, recipient and normalized payload. An identical replay returns the original public UUID. Different content under the same project and key returns `409`.
- Each project can hold several API keys. Generate a public lookup ID and a random 32-byte secret with Python's `secrets` module. Issue `pulse_<public_id>.<secret>` once. Persist the public ID and the result of Django's `make_password()`. Check the secret with `check_password()` and reject revoked keys.
- Keep raw keys out of model representations, fixtures, migrations, logs and Git. Load provider credentials from the environment. ProviderConfig stores only non-secret settings.

### Delivery, attempts and dispatch

| Record | Initial value | Other allowed values or meaning |
| --- | --- | --- |
| Delivery | `PENDING` | `PROCESSING`, `PROVIDER_ACCEPTED`, `RETRY_PENDING`, `FAILED`, `OUTCOME_UNKNOWN` |
| Attempt | `STARTED` | `PROVIDER_ACCEPTED`, `TRANSIENT_FAILURE`, `PERMANENT_FAILURE`, `OUTCOME_UNKNOWN` |
| Outbox | `published_at = NULL` | `available_at` indicates when work is due. A publication timestamp alone cannot prove a worker processed the task. |

Use database checks for allowed status values and `attempt_number >= 1`. Each retry adds an attempt. Store a sanitized error category and optional provider reference. The [delivery notes](../notes/delivery.md) explain the state transitions.

**Recovery rule** — If the worker may have initiated the call and cannot prove the outcome, record `OUTCOME_UNKNOWN` and stop automatic resends. Only confirmed transient non-acceptance can trigger a bounded retry. Provider acceptance alone cannot establish inbox delivery.

## Migration and development setup

1. Each app owns its initial migration. Create tenancy first, then notification configuration, then notifications. Declare cross-app migration dependencies.
2. Install the two functions and six trigger registrations from ADR-005 through reversible migrations. Create shared functions before dependent registrations. Finalize Notification constraints after D3.2.
3. **seed_pulse** runs separately from migrations. Create Pulse Demo, project `storefront`, a key, `ORDER_CONFIRMED`, an order confirmation template with `{{ order_id }}` and provider `LOCAL_EMAIL` with sender `notifications@example.com`. Show a newly issued key once in an interactive development session. Never print it in CI. A second run preserves existing rows and credentials.

Start with primary key, foreign key and uniqueness indexes. Consider a partial index on `Outbox.available_at` for unpublished rows once the relay queries are available. Check recovery queries separately because previously published work may still be eligible.

## PostgreSQL verification plan

These are planned checks. Keep actual results in the implementation PR and [issue checklist](../notes/models.md).

| Scenario | Expected result |
| --- | --- |
| Clean database, rollback and reapplication across apps | Verify migration dependencies, ownership constraints and absence of model drift. |
| Internal keys and public notification IDs | Check bigint references and UUID v4 generation. Reject missing or duplicate public IDs and verify the UUID stays fixed across updates. |
| Same slug or configuration code in separate organizations, same intent code in separate projects | Allowed across scopes. Reject duplicates within scope. |
| Ownership guards | Reject reassignment on all five protected tables via bulk updates and SQL. Allow unchanged owners in normal saves. |
| Cross-organization project, template or provider on an intent | Reject each invalid pair, including writes that bypass Django validation. |
| Notification uses another project's intent | Reject within the same organization and across organizations. Accept the correct pair. |
| Duplicate or empty idempotency key | Reject empty keys and duplicates within a project. Accept the same key in a different project. |
| Multiple API keys, valid secret, wrong secret, revoked key | Verify only valid active keys. Confirm no plaintext in stored rows, representations or captured logs. |
| Initial states, invalid states and duplicate child rows | Verify defaults. Reject unsupported values, a second delivery or a second outbox record. |
| Multiple attempts and uncertain acceptance | Accept distinct positive attempt numbers and `OUTCOME_UNKNOWN`. Reject zero and duplicate numbers. |
| Seed twice, then inspect ownership and key verification | One coherent setup. The original credential still works and is never displayed again. |

Run the root README Compose checks, including Django system checks, migration checks, `test pulse` and the HTTP readiness check. Also run `makemigrations --check --dry-run`. Use synthetic data throughout.

## Follow-up questions

- **Before #3** — Preserve the template selected at acceptance across queue delays and retries. Decide how to persist that choice and the selected route. [Bulk corrections and Redis caching](../notes/backlog.md#post-v1-template-corrections) are deferred beyond V1.
- **#4 and #6** — Define claims, attempt-start markers, eligible republication, stale-worker protection, persisted retry schedules and limits. The proposed status fields alone cannot enforce safe transitions.
- **#5 and #7** — Specify the sanitized status response and select one real provider behind the adapter.

Once Sai approves a decision, record its date, rationale and consequences in the [decision index](../decisions/index.md). Keep this RFC as the proposal that informed the review.

## Technical references

- [PostgreSQL 16 constraints](https://www.postgresql.org/docs/16/ddl-constraints.html) and [Django 5.2 composite key limitations](https://docs.djangoproject.com/en/5.2/topics/composite-primary-key/)
- [Reversible Django migration operations](https://docs.djangoproject.com/en/5.2/ref/migration-operations/)
- [Django password hashers](https://docs.djangoproject.com/en/5.2/topics/auth/passwords/) and [Python secret generation](https://docs.python.org/3.12/library/secrets.html)
