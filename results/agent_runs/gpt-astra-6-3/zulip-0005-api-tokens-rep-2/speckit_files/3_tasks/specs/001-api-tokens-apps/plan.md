# Implementation Plan: API Tokens & Connected Apps

**Branch** `001-api-tokens-apps` (Spec Kit selector, Git detached at
`3ed5a54415`) · 2026-12-25 · [Specification](spec.md)

## Summary

Keep one acting Zulip account per integration. Add independent grants and
replaceable credentials, enforce them at authentication and resource access,
and use the same grant lifecycle for browser-approved apps. Keep legacy
keys and login independent. Deliver in coherent backend slices with tests
and API documentation, followed by web controls and help.

## Technical Context

- Python ≥3.10, Django ORM, PostgreSQL, Tornado, RabbitMQ workers,
  cryptography, TypeScript 6, Handlebars and CSS in the existing Zulip
  server and web app. Support Linux Cloud and self-hosted deployments.
- Django backend and OpenAPI tests, Node unit tests and Puppeteer browser
  checks. Updated Python and JavaScript clients are external dependencies.
  Mobile uses browser handoff.
- Design for 50 active grants per human and 10 per bot. Enforce changes
  by next request or delivery. Start rotations within ten minutes and
  warn by 130 minutes. Benchmark indexed lookup, query counts, long-poll
  fanout and worker backlog against legacy traffic before rollout.

## Constitution Check

Before research, pass. The constitution is an unratified placeholder with
no enforceable clauses. Apply AGENTS.md compatibility, testing, review and
documentation guidance. After design, pass. Additive schema and interfaces
leave current clients intact. Require security, migration and API review
before deployment. No unresolved design questions or exceptions.

## Project Structure

### Documentation (this feature)

Under `specs/001-api-tokens-apps/`, [research](research.md) records Phase 0
decisions. Phase 1 includes [model](data-model.md), [contracts](contracts/api.md)
and [validation](quickstart.md). Task generation is separate.

### Source Code (repository root)

1. **Foundation and governance (FR-01–05, 19–23).** Add
   `zerver/models/api_tokens.py`, model exports, additive `zerver/migrations/`
   and realm group configuration. Centralize locked transitions in
   `zerver/actions/api_tokens.py`. Wire password changes including reset
   and deferred saves, and deactivation including bot paths through
   `zerver/actions/user_settings.py` and `zerver/actions/users.py`.
   Revoke in the account transaction. Queue notifications after commit.
   Keep legacy regeneration independent. Record safe activity separately
   from RealmAuditLog. Redact query keys at proxy, application, error and
   webhook logging boundaries before enabling issuance.
2. **Scoped execution (FR-06–09).** Inventory all key consumers and map
   each method and operation to the exact FR-07 table in a shared
   `zerver/lib/api_tokens.py` policy. Deny missing mappings and check
   actual subactions in mixed endpoints. Carry context from
   `zerver/decorator.py` through `zerver/lib/request.py` to final actions,
   retaining existing account permission checks and attribution. Prevent
   indirect credential or grant management. Apply mandatory channel IDs
   in `zerver/lib/narrow.py` and `zerver/views/message_fetch.py` before
   search, match, counts and pagination. Check single objects, reactions,
   send and webhook destinations, both move ends, subscriber, topic and
   channel metadata. Deny DMs and creation outside a restricted set.
   Check attachment references against visible messages on every download,
   including local and S3 paths. Proxy restricted content without reusable
   storage redirects. Check send rights again when attaching uploads.
3. **Live access.** Filter snapshot sections and replay in
   `zerver/lib/events.py`. Bind queues to token and generation in
   `zerver/tornado/event_queue.py`, including persistence and restore.
   Check ownership in access_client_descriptor, narrow accepts_event,
   and batch revalidate current grants and message visibility before
   fetch_events and finish_current_handler return. Drop stale content or
   force fresh registration. Wake waiting handlers on invalidation and
   enforce clock deadlines independently. Preserve legacy queue behavior.
4. **Consent (FR-10–15).** Implement the contract in
   `zerver/views/api_tokens.py` and `zproject/urls.py`. Share grant
   validation with creation. Bind reviews to revision and current actor,
   serialize claims and changes, and send review links after commit.
5. **Automation (FR-16–23).** Run a minute scan via a Django management
   command and Puppet cron. Lease due rows with skip-locked batches.
   Dispatch IDs to a dedicated `zerver/worker/` consumer. Recheck switch,
   owner, generation, expiry and destination revision immediately before
   sending. Cancel superseded work. Retry the same replacement at elapsed
   5, 15, 35, 70 and 120 minutes. Alert acting user on exhaustion and
   monitor queue lag. Send issuance receipts with placeholder zuliprc,
   distinct recipient reminders at seven and one day, skipping missed
   windows. Leave digests alone. Schedule retention and aggregate reporting.
6. **Presentation and compatibility.** Follow `web/src/settings_account.ts`
   and `settings_bots.ts` with shared components in `web/templates/` and
   `web/styles/`. Cover personal, owned bot, connected app, review,
   organization and profile surfaces. Clear secret dialogs on close.
   Update `api_docs/api-keys.md`, OpenAPI and matching unmerged changelog
   via tools/create-api-changelog, and `starlight_help/src/content/docs/`.
   Test supported clients with automatic filters. Label Full access key
   and recommend scoped tokens at GA.

## Rollout and complexity

Partner review 2027-01-19, internal and client validation 2027-02-08,
Cloud and Server 12.0-beta1 beta 2027-03-15, GA 2027-05-24. Deploy schema
before readers and workers, then expose controls. Require all serving
processes to enforce grants before issuance. On rollback disable scoped
use, consent, issuance and delivery across processes, invalidate queues
and preserve records and legacy access. No constitutional violations.
