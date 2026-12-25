# Implementation Plan: API Tokens & Connected Apps

**Branch** `001-api-tokens-apps` (Spec Kit identifier, detached checkout)  
**Date** 2026-12-24 · **Input** [Feature specification](spec.md)

## Summary

Add scoped human and bot credentials alongside existing keys. Share one
authorization policy across Django, Tornado and background delivery. Bind
consent to the exact proposal and acting account. Keep lifecycle records
separate from ordinary organization audit events.

## Technical Context

- **Language and platform** — Python >=3.10 per pyproject.toml, repository
  Django and Tornado versions, TypeScript, Handlebars and CSS. Zulip Cloud
  and self-hosted Server, with mobile browser handoff.
- **Storage and dependencies** — PostgreSQL for durable grants, row locks,
  sampled activity and delivery state. Existing RabbitMQ workers, event
  queues, group permissions, email and Notification Bot. No new service.
- **Testing** — Django backend and transaction tests, OpenAPI examples,
  Node and Puppeteer, existing lint and type checks.
- **Performance and scale** — 50 active human or 10 bot grants per account.
  Indexed digest lookup, set-based channel predicates and batch event checks.
  No positive authorization cache across requests. Conditional minute updates
  and hourly unique samples bound writes. Measure query counts and poll latency
  on busy queues. Monitor due lag against ten minutes and attempts against ten seconds.

## Constitution Check

Before research the constitution contained only template placeholders and
imposed no ratified gates. Repository review covered compatibility, additive
schema changes, explicit security boundaries, documentation and tests.

After design these checks pass at planning level. Existing keys require no
migration. Each delivery slice below includes its tests and documentation.
Review the permission matrix, migration sequence and secret handling before
deployment. Runtime acceptance remains in [quickstart.md](quickstart.md).

## Project Structure

### Documentation (this feature)

`specs/001-api-tokens-apps/` contains [spec.md](spec.md), this plan,
[research.md](research.md), [data-model.md](data-model.md),
[contracts/api.md](contracts/api.md) and [quickstart.md](quickstart.md).

### Source code (repository root)

Extend the existing monolith in dependency order. Names for new modules are
proposals. Keep mechanical extractions separate from behavior changes.

1. **Policy and storage (FR-001–006, 020, 023).** Add api_tokens modules in
   `zerver/models/`, `zerver/actions/` and `zerver/lib/`, model exports,
   additive `zerver/migrations/`, realm group settings and default-on
   API_TOKENS_ENABLED in `zproject/default_settings.py`. Centralize locked
   issuance, edits, rotation and revocation. Wire password changes including
   resets and deactivation in account actions before allowing issuance.
2. **Enforcement (FR-007–009, 025).** Extend `zerver/decorator.py` and
   `zerver/lib/request.py`. Build an explicit resolved-route and method
   registry with parameter-specific checks. Test all URL families for
   classification or intentional denial. Apply grant predicates in
   `zerver/views/message_fetch.py`, `zerver/lib/narrow.py`, send/edit actions,
   stream and subscription views, webhooks and `zerver/views/upload.py`.
   Cover local and object storage. Implement queue binding and final delivery
   checks from research before exposing token creation. Wake pending polls on
   changes and schedule cutoff wakeups. Preserve legacy key regeneration,
   client login and existing full-key behavior.
3. **Consent and inventory (FR-010–016, 020).** Add typed views under
   `zerver/views/` and routes in `zproject/urls.py`. Share grant validation
   between manual and app issuance. Check actual ability to exercise requested
   powers against current role, group and channel rules, then recheck each
   operation at runtime. Publish participant-specific refresh events after
   commit. Keep secret fields out of serializers and event payloads.
4. **Rotation and operations (FR-017–024).** Add supervised command in
   `zerver/management/commands/`, worker in `zerver/worker/` and deployment
   configuration for Cloud and Server. Claim due rows with skip-locked leases,
   recover abandoned work, enqueue IDs after commit and deduplicate attempts.
   Run expiry reminders, cleanup and failure notices independently of delivery.
   Use `templates/zerver/emails/` for creation/approval receipts with blank
   zuliprc key and reminders at seven and one days when crossed. Resolve
   distinct recipients at send time and route bot mail to current owner.
   Leave digests alone. Aggregate creations by realm, scoped requests over
   authenticated key traffic, approvals over decided proposals and elapsed
   time since submission, successful deliveries over distinct attempted
   rotations. Count before sampling, exclude tests and retries from totals.
5. **Browser and release (FR-002–006, 010–021, 025).** Extend
   `web/src/settings_account.ts`, `web/src/settings_bots.ts`, organization
   settings and profiles with shared forms under `web/src/`, `web/templates/`
   and `web/styles/`. Localize powers and dates, support keyboard navigation
   and invalidate stale consent. Pair each backend change with
   `zerver/tests/`, `zerver/openapi/zulip.yaml`, feature level and double-entry
   changelog via `tools/create-api-changelog`. Update `api_docs/api-keys.md`,
   server configuration docs, `starlight_help/src/content/docs/` and web tests.
   At GA label existing credentials Full access key and recommend scoped use.

Deploy schema first, then compatible readers, workers and UI. Enable issuance
only once every serving process enforces grants. Beta targets 12.0-beta1 on
2027-03-15 and GA 2027-05-24 subject to acceptance. For rollback disable
scoped use and delivery across processes, drain jobs and invalidate queues,
keeping revocation available and schema intact. Revalidate due work on resume.

## Complexity Tracking

No constitution exceptions. The persistent delivery state and queue checks
address retry and permission changes that span requests.
