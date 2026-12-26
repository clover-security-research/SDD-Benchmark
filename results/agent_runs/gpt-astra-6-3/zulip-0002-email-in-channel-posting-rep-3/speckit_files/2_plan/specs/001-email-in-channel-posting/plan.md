# Implementation Plan: Email-In Channel Posting

**Branch** `001-email-in-channel-posting` (Spec Kit identifier, detached checkout) | **Date** 2026-12-26 | **Spec** [ZS-5120](spec.md)

## Summary

Extend Zulip's inbound mail service with an opt-in route for verified senders. Resolve the destination before matching the author, prepare a single complete message asynchronously and enforce current channel policy at commit. Keep legacy addresses and notification preferences intact.

## Technical Context

| Area | Choice |
| --- | --- |
| Language and platform | Python 3.10+ per pyproject.toml, Django on Linux, TypeScript 6 and Handlebars in the Zulip web app |
| Dependencies | Existing email parser and Markdown conversion, RabbitMQ workers, Redis rate limiting, outgoing HTTP and thumbnail workers |
| Storage | PostgreSQL for bindings and outcomes, existing local or object upload storage, separate private expiring original storage |
| Testing | Zulip Django backend tests, Node tests, browser checks and controlled mail fixtures |
| Performance | No network fetch on ingress or inside posting transactions. Bound worker concurrency, time, streamed bytes and retries. Measure queue age and eligible completion against the 98% pilot target. |
| Scope | Three Cloud partners in Q1 2027, self-hosted Server 15.0 afterward. No new notification cadence, DM routing or mail client UI. |

## Constitution Check

**Before research — pass.** The constitution is an unfilled template with no ratified gates. Apply AGENTS.md for architecture review, tests, documentation and coherent commits. Treat the approved spec as controlling scope.

**After design — pass.** No constitutional exceptions. Schedule security, migration, compatibility and cross-subsystem review before implementation rollout. Verification covers access, retries, isolation, content and retention. No new runtime framework is required.

## Project Structure

### Documentation (this feature)

`specs/001-email-in-channel-posting/` contains [spec.md](spec.md), this plan, [research.md](research.md), [data-model.md](data-model.md), [contracts/email-in.md](contracts/email-in.md) and [quickstart.md](quickstart.md). Task generation is separate.

### Source code (repository root)

| Location | Responsibility |
| --- | --- |
| zproject/, zerver/models/, zerver/migrations/ | Default-off settings, URL registration, additive indexed tables and constraints |
| zerver/views/streams.py, zerver/actions/, zerver/openapi/ | Settings permissions, atomic changes, API schemas and changelog |
| web/src/stream_edit.ts, web/templates/stream_settings/ | Localized manager controls alongside the existing address modal |
| zerver/lib/email_notifications.py, zerver/lib/email_mirror_helpers.py | Notification bindings and address recognition |
| zerver/management/commands/send_to_email_mirror.py, zerver/lib/email_mirror_server.py, zerver/worker/email_mirror.py | Trusted intake and dispatch before legacy address validation |
| zerver/lib/email_mirror.py, zerver/lib/email_in.py (new), zerver/worker/ | Shared MIME helpers, orchestration, preparation, feedback and cleanup |
| zerver/tests/, web/tests/, docs/production/, starlight_help/src/content/docs/ | Regression fixtures, settings tests, deployment and user guidance |

## Delivery design

1. **Control plane (FR-001–006).** Add nullable or separate configuration without rewriting legacy tables. Absence means disabled. Provision hosts and trusted adapters first. Implement the [settings contract](contracts/email-in.md) with role checks on every request. Keep secrets out of subscription events. Document API changes in OpenAPI, both changelog locations and the feature level. Pair UI changes with localized help, keyboard and visual checks.
2. **Intake and posting (FR-003–009, 015).** Capture the envelope before legacy validation. Persist and deduplicate before charging a sender. Resolve credentials and verify identity before processing files. For replies load the live reference and check current read access. At finalization lock the receipt, route, applicable grants and reference in consistent order, refresh authorization and use check_send_stream_message_by_id or its underlying checked preparation and do_send_messages within one transaction. Use the same lock protocol for revocation. Publish effects after commit. Never reuse a successful preflight as final authorization.
3. **Content (FR-007, 010–012).** Normalize new subjects with strip_from_subject and standard topic length and empty-topic policy. Select one usable alternative, preferring rich HTML, strip quoted history, preserve formatting and escape unintended mentions. Validate MIME structure, aggregate limits, filenames and decoded bytes before posting. Stage ordinary uploads as the effective author, reuse CID uploads in place and append remaining files once. Fetch permitted images in preparation workers before final send. Use normal asynchronous thumbnail generation. Clean abandoned uploads without removing claimed files.
4. **Recovery and operation (FR-013–017).** Apply the [failure contract](contracts/email-in.md) and [receipt lifecycle](data-model.md). Add scheduled cleanup, stalled receipt recovery and operator-only outcome reporting. Test each change in its owning commit, including legacy paths.
5. **Rollout.** Run [validation](quickstart.md) on staging before enabling each partner. Monitor outcomes, worker backlog, feedback failures and overdue raw deletion. Stop new issuance and posting via EMAIL_IN_ENABLED on any isolation failure. Keep reserved hosts closed to legacy dispatch, continue cleanup and retain bindings for controlled recovery. Recheck pilot criteria before expanding.

## Complexity Tracking

No gate violations.
