<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Implementation Plan for Access Requests for Files and Folders

**Feature** `001-access-requests` (detached checkout) · **Date** 2026-12-08 · **Input** [Feature specification](spec.md)

## Summary

Extend numeric Files links and the Sharing sidebar with access requests. Keep the request lifecycle in `files_sharing`, use ordinary shares to grant access, and use current filesystem and sharing authority for every disclosure and decision. Support local, verified email and verified federated requesters, capability-based email decisions and requester status, and View-only folder rules.

## Technical Context

| Area | Design |
|---|---|
| Languages | PHP 8.3+ per composer.json, TypeScript and Vue 3.5 via the repository frontend build |
| Dependencies | Nextcloud AppFramework, Files, OCP Share and DB APIs, existing mail and federation providers, notification and Activity managers |
| Storage | Nextcloud migrations and QBMapper on supported instance databases, with SQLite and PostgreSQL exercised in validation |
| Testing | PHPUnit unit and integration suites, Vue tests and live Nextcloud browser and mail/federation checks |
| Platform | Nextcloud 36 web interface, including mobile browsers for email confirmation |
| Performance | Measure the 30-second eligible request target and same-flow auto-approval. Page sidebar lists, batch expiry and keep delivery off the decision transaction. |
| Constraints | Enforce the instance sharing policy and actor authority, support legacy numeric links, require explicit POST for decisions, and keep public disclosure neutral. |
| Scope | Owner-storage files and folders across Files, login, sidebar, notifications, email, public request/status pages, admin settings, Activity, audit and opt-in telemetry |

## Constitution Check

The constitution is an unratified template. Apply the repository contribution requirements as the planning gates. Before research, the scope fits the bundled apps and existing share system. After design, the gates pass through server-side authorization before mutations, reuse of providers and framework services, repository-native tests and a live validation guide. Implementation review must manually verify the access checks, run the PHP autoloader checker for new PHP files and verify the public share and embedded consumers of any shared component. Before implementation, discuss the cross-app design with maintainers. Follow the repository AI disclosure and human DCO requirements for any upstream contribution. No complexity exemption is required.

## Project Structure

| Path | Responsibility |
|---|---|
| `apps/files/lib/Controller/ViewController.php`, `apps/files/src/`, `core/Controller/LoginController.php` | Preserve Files link behavior for accessible items, expose neutral fallback and login entry |
| `apps/files_sharing/appinfo/routes.php`, `apps/files_sharing/lib/` | AppFramework routes, projections and policy services, DB mappers and migrations, notifications, jobs and admin settings |
| `apps/files_sharing/src/`, `apps/files_sharing/templates/` | Sharing sidebar requests and rules, public form, confirmation and status |
| `lib/private/Share20/`, `apps/sharebymail/`, `apps/federatedfilesharing/` | Existing provider policy and grant paths, with focused extensions where transaction or verification support is needed |
| `apps/admin_audit/`, `apps/files_sharing/tests/`, `apps/files/tests/`, `tests/` | Audit event integration and regression coverage at the owning app and core boundaries |

## Design and validation sequence

1. Establish migrations, shared policy/disclosure services, pending-slot serialization and transaction-safe share writes. Prove rollback, duplicate suppression and ordinary sharing compatibility.
2. Deliver numeric-link and local request flows, including direct and inherited upgrade, sidebar decisions, notifications, email confirmation and private status.
3. Add verified email and federation flows, using the same lifecycle and provider policy. Validate both origin and receiving instances.
4. Add folder rules, expiry and delivery jobs, administrator controls, Activity, audit and opt-in aggregates. Validate all requester types and authorization changes on live fixtures.

[Research decisions](research.md) · [Data model](data-model.md) · [Interface contract](contracts/access-requests.md) · [Validation guide](quickstart.md)
