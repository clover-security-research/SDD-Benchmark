<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Implementation Plan: Access Requests for Files and Folders

**Spec Kit branch** `001-access-requests` · **Checkout** detached HEAD · **Date** 2026-12-24 · **Specification** [spec.md](spec.md)

## Summary

A recipient following an internal link can ask the people who can share that item for access. Keep successful Files navigation intact. Put the request lifecycle in the bundled files_sharing app and route every decision surface through the same authorization and grant service. An approved request creates or upgrades an ordinary owner-managed share. A separate delivery record lets mail and notification retries proceed without repeating the grant.

## Technical Context

| Area | Design |
|---|---|
| Runtime | Nextcloud 36.0.0 dev, PHP ^8.3, AppFramework controllers and dependency injection, Vue 3.5 and TypeScript, Node 24 build tools. Reuse installed libraries. |
| Storage | App migrations over IDBConnection on supported Nextcloud databases. Ordinary share records remain provider-owned. Use indexes for pending slots, expiry sweeps, recipient dismissal and ancestor rule lookup. |
| Clients | Authenticated Files/sidebar, login page, public request/status and mobile mail confirmation. Keep existing public share URLs and embedded file navigation compatible. |
| Tests | PHPUnit for lifecycle, policy and provider logic, SQLite and PostgreSQL integration for competing transitions, Vitest for card/selector state, Behat and live browsers for workflows. |
| Scale | Personal storage only. Expand large group/team audiences in batches with deduplication against the submission snapshot. Dispatch communication asynchronously. Bound public submission to 20/IP/hour. |
| Release measures | Beta from 14 January 2027, freeze 18 February. Validate first-attempt submission within 30 seconds, phone comprehension, grant correctness and 30-day link outcome measures per SC-001–005. |

## Constitution Check

**Before research — pass.** The repository constitution is an unratified template with no operative principles. Apply AGENTS.md contribution, access-control, scope, licensing and testing requirements. The design uses existing bundled apps and dependencies. Given the provider and federation changes, discuss the design in a maintainer ticket before implementation.

**After design — pass.** Authorization precedes metadata disclosure, rule evaluation and grant creation. Each behavior has a planned unit or integration check and live acceptance path. New PHP files require the autoloader checker. Human verification on a live instance precedes submission. Stage review by subsystem to keep changes focused. No constitutional exception is needed.

## Project Structure

| Repository area | Planned responsibility |
|---|---|
| `apps/files/lib/Controller/ViewController.php`, `core/src/views/Login.vue` | Preserve successful numeric links and trash handling. Offer the common request card from the missing-file path and eligible login redirects. |
| `apps/files_sharing/lib/`, `appinfo/`, `src/`, `templates/` within the app | Add request/rule storage, controllers, policy and lifecycle services, jobs, events and localized views. Register services/routes and refresh response definitions/OpenAPI. Extend files-sidebar.ts and the recipient's own share entry. |
| `lib/private/Share20/`, `apps/sharebymail/`, `apps/federatedfilesharing/`, `apps/federation/` | Reuse share manager validation, implement staged owner grants and provider delivery, verified partner identity and restricted trusted destinations. |
| `apps/settings/lib/Settings/Admin/Sharing.php`, `apps/settings/src/sections/sharing/` | Extend existing Sharing settings initial state, persistence and UI. Apply the same server-side bounds to writes outside the UI. |
| `apps/files_sharing/lib/Notification/`, `Activity/` within that app, `apps/admin_audit/` | Publish typed lifecycle events after commit, project per-user notifications/Activity, subscribe in admin audit. Owner and authorized deciders receive Activity. |
| `apps/files_sharing/tests/`, colocated Vue specs, `build/integration/` | Cover app behavior, cross-provider races and live scenarios. Extend core, Files, settings and provider tests where their behavior changes. |

## Implementation sequence

1. **Local request and decision (FR-001–010).** Introduce records and conditional transitions, policy/eligibility and the authorized card projection. Wire the numeric link fallback, local request, status mail and withdrawal. Provide the Requests section, notification actions and deliberate mobile email decisions. Implement owner-scoped user grants and in-place upgrades before exposing approvals.
2. **External identities and grants (FR-003, 008–010, 012).** Connect the single form, browser-bound verification and partner identity exchange. Stage provider-specific grants and deliver verified outcomes using the ordinary share links and mount mechanisms. Test provider failures and independent owner revocation for each kind.
3. **Rules, operations and rollout (FR-011, 013–015).** Add current-ancestry matching for View and folder rule controls. Integrate settings and expiry checks into all earlier paths before release. Publish creation, human/automatic decision, withdrawal, expiry and rule events. Include actor, rule/creator, requester kind/identifier, item/path, level and resulting share as applicable in restricted audit records. Expose aggregate reporting only after opt-in.
4. **Acceptance.** Count one completed numeric navigation per open. Distinguish opened, request form and final not-found. Use all numeric opens as the denominator and equivalent baseline instrumentation before enabling requests. Compare the first and preceding 30 days only when opted in across both periods. Count accepted requests by kind, compute median creation-to-decision duration for approvals/declines, and divide email and rule decisions separately by all decisions. Report empty denominators as unavailable.

## Design artifacts

- [Research decisions](research.md)
- [Records, permissions and lifecycle](data-model.md)
- [HTTP and UI contracts](contracts/access-requests.md)
- [Validation quickstart](quickstart.md)
