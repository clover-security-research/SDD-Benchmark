<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# Implementation Plan: Access Requests for Files and Folders

**Spec Kit branch** `001-access-requests` (detached Git checkout) · **Date** 2026-12-24 · [Feature specification](spec.md)

## Summary

Extend bundled Files & Sharing so an existing numeric link can lead to a request, a deliberate decision and an ordinary owner-revocable grant. The critical boundary is the distinction between finding a node to route a request, disclosing it to a visitor and granting permissions on behalf of its owner. Put those checks in the server service used by Files, mobile email decisions and folder rules.

## Technical Context

| Area | Design |
| --- | --- |
| Platform | Nextcloud Server 36.0.0 dev, PHP ^8.3, AppFramework controllers, existing OCS APIs and share providers. |
| Client | Vue 3, TypeScript, Nextcloud Vue components, Vite, Node 24 and npm 11 per root package manifest. |
| Storage | Portable Nextcloud migrations, DBAL, indexed pending queue, ordinary share provider records, app configuration and scheduled jobs. |
| Verification | PHPUnit, Vitest, existing Behat sharing/federation integration suites and live browser/mail validation. Exercise concurrent decisions with independent connections on PostgreSQL as well as SQLite functional coverage. |
| Targets | Desktop Files, signed-out login/status forms and mobile email. Personal files/folders only. Optional provider absence must degrade gracefully. |
| Performance | Keep successful link opens on the existing fast path. Queue routing and fan-out for blind submissions, page the inbox per item and bound expiry batches. Beta targets are 90% unaided submissions under 30 seconds, fewer than 2% not-found link opens and 90% outcome comprehension. |

## Constitution Check

Before research, `.specify/memory/constitution.md` contained an unratified template with no operative principles. Repository gates apply: scoped changes, server-side access checks before effects, coverage for changed behavior, accessible localized UI and live validation before submission. Planning passes these gates. After design, the contracts bind all grant paths to the same checks, the data model addresses replay and competing decisions, and the quickstart maps the behavior to tests. Runtime verification remains an implementation gate. Discuss the cross-app design in a maintainer ticket before implementation and review in focused increments.

## Project Structure

| Area | Repository location and planned change |
| --- | --- |
| Link entry and login | `apps/files/lib/Controller/ViewController.php`, `core/Controller/LoginController.php`, `core/src/views/Login.vue`. Supply optional request capability when files_sharing is available. |
| Requests and decisions | `apps/files_sharing/lib/` for controllers, proposed services/mappers, migrations, config, background jobs and listeners. Register routes, jobs and listeners using appinfo and AppInfo conventions. |
| Client and schema | `apps/files_sharing/src/views/SharingTab.vue`, `apps/files_sharing/src/components/`, public templates and app OpenAPI schema. Extend sharing admin settings under `apps/settings/`. |
| Grants and identities | `lib/public/Share/`, `lib/private/Share20/`, `apps/sharebymail/`, `apps/federatedfilesharing/` and `apps/federation/`. Keep provider-specific effects in providers and isolate optional partner, team, absence and version lookups behind app services. |
| Delivery and reporting | `apps/files_sharing/lib/Notification/`, `Activity/` and `OpenMetrics/` under the same lib directory, platform mailer and `apps/admin_audit/lib/Listener/`. |
| Tests | `apps/files_sharing/tests/`, colocated Vue specs, core login tests, `build/integration/sharing_features/`, `build/integration/federation_features/` and browser coverage. |

## Delivery sequence

1. **Local manual path (FR-001–009, FR-011–012).** Introduce additive schema, policy and commands. Resolve eligible personal nodes, snapshot the audience, support masked cards and send confirmation, notifications and mail. Integrate status, expiry, sidebar, approval and revocation via existing share management. Establish owner-managed upgrade and provider idempotency tests before adding external identities.
2. **External entry and providers (FR-001–003, FR-008–011, FR-015).** Introduce the public form, scoped partner discovery and mailbox assurance. Wire provider-specific password and expiry handling, owner visibility, deliberate phone actions and separate requester capabilities. Disable entry points when effective settings prohibit requests.
3. **Folder rules and operational controls (FR-013–017).** Apply rules through the same grant command, provide history and admin settings. Publish creation, manual/automatic approval, decline, withdrawal, expiry and rule changes to owner and eligible deciders' Activity and admin audit. Include requester kind/identifier, item ID and event-time path, level, actual actor/rule creator and resulting share ID as applicable. Keep delivery idempotent. Collect only opted-in aggregates: request counts by type, median time from creation to decision, email/rule fractions of decisions and not-found fraction of numeric opens. Count once at final link outcome, including the Files fallback, and define the same denominator for baseline and beta.

## Design artifacts

[Research decisions](research.md) · [Data model and transitions](data-model.md) · [Interface contracts](contracts/access-requests.md) · [Quickstart and acceptance checks](quickstart.md). The proposed release is 36.0.0 with design-partner beta January 14 and feature freeze February 18, 2027.
