# Implementation Plan: API Tokens & Connected Apps

**Branch** `001-api-tokens-apps` (Spec Kit identifier, detached checkout) | **Date** 2026-12-26 | [Specification](spec.md)

## Summary

Add independently revocable grants to Zulip's existing authentication paths. Keep permissions bounded by the acting account and enforce scope and channel limits through final delivery. Build personal issuance, consent, operations and offboarding on the same grant lifecycle.

## Technical Context

- **Language/Version** Python ≥3.10, Django 5.2, TypeScript 6 and Handlebars.
- **Primary dependencies** Tornado, RabbitMQ workers, requests, cryptography, Smokescreen and existing email and Notification Bot infrastructure.
- **Storage** PostgreSQL authoritative for grants, claims, due work and history. No positive authorization cache.
- **Testing** Django backend and OpenAPI tests, Node, browser settings tests and timed acceptance exercises.
- **Platform and type** Multi-tenant Linux web service and web client for Cloud and self-hosted deployments. Mobile browser handoff.
- **Performance and scale** 50 human or 10 bot grants per actor. Batch due work every minute, start within ten minutes, coalesce last-use writes per minute and sample hourly. Measure query counts and event latency against legacy clients at capacity.
- **Constraints** No legacy migration, one-time disclosure, immediate withdrawal, bounded delivery retries and retention. External client releases may improve convenience only.

## Constitution Check

Before research, pass. The constitution contains unfilled template fields and establishes no additional gates. Apply Zulip compatibility, migration, documentation and testing guidance. After design, pass. Additive schema, unchanged legacy paths, explicit authority boundaries and [validation](quickstart.md) cover those checks. Require security and migration review before deployment. No exceptions.

## Project Structure

### Documentation

Under specs/001-api-tokens-apps/ this plan accompanies [research.md](research.md), [data-model.md](data-model.md), [contracts/api.md](contracts/api.md) and [quickstart.md](quickstart.md). Task generation is separate.

### Source code

Extend the existing monolith in dependency order. Keep tests and API documentation with each behavior change.

1. **Policy and lifecycle (FR-01–03, 12–13, 18).** Add models in zerver/models/, migrations in zerver/migrations/ and transactional services in zerver/actions/api_tokens.py. Wire password and deactivation paths in user_settings.py and users.py including resets and bulk changes. Use independent server settings in zproject/. Disable issuance, connection, rotation and use together while retaining inspection and revocation.
2. **Enforcement (FR-04–06, 20).** Integrate zerver/decorator.py and zerver/lib/request.py as described in research. Inventory every key entry point and map resolved methods to the contract. Share resource predicates across zerver/views/, zerver/lib/, webhook sends and upload authorization. Bind queues to grant and credential generation in zerver/tornado/descriptors.py including persistence. Recheck before dequeue and held responses, wake on permission changes and enforce time deadlines without waiting for events. Preserve ordinary audit, receipt and edit identity.
3. **Consent and settings (FR-07–12).** Register views in zproject/urls.py. Implement revision-checked transitions, publish invalidations after commit and refresh open dialogs. Extend web/src/settings_sections.ts and settings_panel_menu.ts with Personal and Organization API tokens & apps, Connected apps, Requests and Activity. Use web/templates/settings/ dialogs, translated Needs approval labels, Connect or Ask an administrator, one-time Copy and Download zuliprc, policy-aware dates and explicit restricted-empty state. Extend web/src/user_profile.ts for activity and admin departure history.
4. **Operations (FR-13–19).** Schedule indexed batches via zerver/management/commands/ and deployment cron. Use locked due rows, leases and idempotent zerver/worker/ jobs carrying IDs only. Recheck version, destination approval and enabled state before each send. Email actor or bot owner a placeholder zuliprc receipt with terms. Schedule seven- and one-day warnings after issuance for contact and distinct requester, rechecking edits and deduplicating. Leave digests alone. Report realm creation totals, scoped requests divided by scoped plus legacy authenticated requests, approved proposals over resolved proposals, mean approval delay and successful rotations over terminal delivery cycles. Count traffic before sampling and outcomes once per transition.
5. **Release (FR-20).** Update zerver/openapi/zulip.yaml, feature level and double-entry changelog, api_docs/ and starlight_help/src/content/docs/. Review with partners Jan 19, internal Feb 8, Cloud and Server 12.0-beta1 Mar 15, GA May 24 (2027). At GA label legacy credential Full access key and recommend scoped tokens. Deploy schema before consumers, enable workers before traffic and exercise disable switch for rollback. Preserve revoked state through rollback.
