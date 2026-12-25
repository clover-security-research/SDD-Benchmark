<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Implementation Plan: Access Requests for Files and Folders

**Spec Kit feature** `001-access-requests` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Extend Files & Sharing so a recipient can request a file, folder or direct-share upgrade from an internal link. An authorized decision produces an ordinary owner-managed share. Keep the request lifecycle in files_sharing and reuse it from Files, notifications, email and inherited rules.

## Technical Context

| Area | Implementation context |
| --- | --- |
| Platform | Nextcloud 36 web application. PHP ^8.3, AppFramework controllers, OCS JSON, Vue 3.5, TypeScript, Vite, Node 24 and npm 11. |
| Dependencies | Existing OCP node, share, group, mail, notification, activity, audit, background-job and configuration interfaces. Email and remote grants depend on available share providers. No new package. |
| Storage | App migrations and IDBConnection/query builder across supported server databases. Indexed pending keys, due requests and delivery work. Reuse the share provider’s ID and the ordinary share lifecycle. |
| Scale | One active request per verified recipient/item. Page pending lists, batch candidate expansion and expiry work, deduplicate notifications. Public submission budget is 20 per IP per hour across both recipient types. |
| Performance and release | Beta January 14, freeze February 18, 2027. Measure 30-second submission and mobile decision comprehension by cohort, plus the 30-day internal-link outcome target in SC-001–005. |
| Verification | PHPUnit for policies and state transitions, database integration for races, Vitest for Vue behavior, Playwright and two live instances for browser, mail and OCM handoff. |

## Constitution Check

Before research, `.specify/memory/constitution.md` contains an unratified template with no operative gates. Repository contribution rules apply. Discuss the cross-app grant and federation interfaces with maintainers before implementation. Review as focused changes covering the local lifecycle, external delivery, and automation/reporting.

After design, the proposed interfaces authorize operations server-side, reuse provider policy, specify behavior tests and live contributor validation, and introduce no dependency or licensing exception. Planning gates pass. Runtime validation belongs to the implementation.

## Project Structure

| Location | Responsibility |
| --- | --- |
| `apps/files/lib/Controller/ViewController.php`, `core/Controller/LoginController.php`, `core/src/views/Login.vue` | Retain normal open/login redirects. Offer the eligible request entry point, including under a webroot. |
| `apps/files_sharing/lib/` | Add request controllers, service and mappers, migrations, expiry and delivery jobs. Extend Config, Capabilities, Notification, Activity and OpenMetrics. Register via app bootstrap and routes, describe OCS response types and update generated API specs. |
| `apps/files_sharing/src/` | Shared card, private status and deliberate decision forms. Integrate Requests/Rules and incoming-share upgrade with the existing sidebar. Check consumers of changed components in public shares, references and Smart Picker. Use server capabilities to expose only applicable actions. |
| `apps/settings/src/sections/sharing/` | Sharing admin controls backed by validated server settings. |
| `apps/sharebymail/`, `apps/federatedfilesharing/`, `lib/private/Federation/` | Policy-compatible credential delivery and scoped, recoverable remote invitation handoff. |
| `apps/files_sharing/tests/`, `tests/Core/`, `apps/files/tests/`, `tests/playwright/` | Service and integration coverage, link/login regressions and end-to-end workflows. Colocate Vue tests with components. |

## Design sequence

1. **Local request and decision (FR-001–013).** Introduce persistence, disclosure projection, pending-key serialization and a single decision service. Wire local link, receipt, status, notification, email confirmation, Requests sidebar and direct-share upgrade. Record lifecycle events alongside each transition.
2. **External recipients (FR-004–005, 011–013, 016–017).** Add public verification, common status and scoped partner transport. Validate direct, email and federated delivery under actual provider policies before enabling each path.
3. **Rules, administration and measurement (FR-014–019).** Apply verified View rules through the same decision service. Ship admin controls, expiry, Activity, audit and opt-in metrics. Include the baseline link counter before the partner rollout.

[Research decisions](research.md) · [Entities and lifecycle](data-model.md) · [Interfaces](contracts/access-requests.md) · [Validation guide](quickstart.md)
