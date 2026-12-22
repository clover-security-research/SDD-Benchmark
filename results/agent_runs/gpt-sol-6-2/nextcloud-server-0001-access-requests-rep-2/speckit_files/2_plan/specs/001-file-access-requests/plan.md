<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# Implementation Plan for File Access Requests

**Feature** `001-file-access-requests` (Spec Kit identifier, detached Git HEAD)  
**Specification** [File access requests](spec.md)

## Summary

Extend existing internal file links and Files Sharing with a request lifecycle for local users and external visitors. Keep access requests in `files_sharing`. Resolve requests through existing sharing policies and providers so approved grants appear in ordinary Sharing administration.

## Technical context

- PHP 8.3 baseline, Nextcloud AppFramework and OCP services, DBAL migrations, background jobs, mail, notifications, Activity and audit events.
- TypeScript and Vue 3 with Nextcloud UI components, Vite, Node 24 and npm 11 per the checkout manifests.
- Use portable database queries and migrations. Exercise SQLite and PostgreSQL for behavior and concurrency, and validate schema portability across supported databases.
- Use PHPUnit, Vitest and the existing Playwright harness plus live Nextcloud validation. Test permission loss, failure recovery and concurrent transitions with persisted state.
- Target Nextcloud 36 with the beta and GA schedule in the spec. Use indexed lookup and bounded background batches. Fetch previews only after authorization and keep profile enrichment off the status-page critical path. Use SC-001 and SC-003 as usability targets and SC-004 as the post-launch outcome.

## Constitution check

**Before research.** The constitution is an unfilled template. Apply the checkout’s AGENTS.md and contribution guidelines. Keep changes scoped, enforce access checks before operations, cover new behavior with tests, use SPDX headers and translation helpers, and plan live validation.

**After design.** The design meets those gates through scoped app services, authorization at read and write boundaries, existing provider policy, and a live validation matrix. No constitution exceptions are required. Provider staging and lifecycle persistence are needed to keep share and request outcomes consistent. Manually review authority, token handling and remote transport before release. Run `build/autoloaderchecker.sh` for new PHP files.

## Source structure

- `apps/files_sharing/lib` owns request controllers, services, persistence, migrations, jobs, notification formatting and Activity integration. Keep request settings alongside existing sharing configuration.
- `apps/files_sharing/src` owns the shared request card, Requests and Rules in Sharing, and status and confirmation entry bundles. Register bundles through the existing Vite setup.
- `apps/files` connects the existing numeric-file fallback and authorized Files sidebar. `core` provides the constrained login entry link using server-generated route state.
- `lib/private/Share20`, `apps/sharebymail` and `apps/federatedfilesharing` own sharing policy and provider staging and delivery changes. `apps/federation` supplies partner administration patterns.
- `apps/settings` hosts Sharing admin controls. `apps/admin_audit` subscribes to request lifecycle events.
- Add coverage in app test directories, `tests/lib/Share20`, co-located frontend specs and `tests/playwright`.

## Design sequence

1. Build request validation, feature settings, storage resolution and disclosure policy. Add migrations and explicit lifecycle transitions. Cover FR-001–004, FR-014 and FR-017.
2. Connect local and public entry, session and capability authorization, recipients, localized mail and notifications, private status, expiry and withdrawal. Preserve existing successful link routing and leave existing public share pages and embedded pickers on their existing sharing actions. Cover FR-005–007, FR-009–010 and FR-014.
3. Stage grants through share policy and providers. Distinguish share delivery and resolution, reconcile ambiguous attempts, and close all actions on terminal resolution. Add the direct-share upgrade affordance and sidebar decision picker. Cover FR-006–009 and FR-013.
4. Add folder rule management, identity verification and automatic View grants through the same service. Integrate approved partner transport, Activity, audit and opt-in aggregates. Cover FR-011–016.
5. Run the quickstart matrix, provider fault injection and permissions review. Use existing translation and accessibility patterns. Any shared component used by authenticated, public or embedded surfaces must have its new actions handled where enabled and gated consistently elsewhere.

## Design artifacts

- [Research decisions](research.md)
- [Data model](data-model.md)
- [Interface contract](contracts/access-requests.md)
- [Validation guide](quickstart.md)
