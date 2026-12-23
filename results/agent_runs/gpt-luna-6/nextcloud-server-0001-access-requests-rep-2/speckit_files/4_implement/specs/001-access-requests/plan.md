# Implementation Plan: Access Requests for Files and Folders

**Branch**: `001-access-requests` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

## Summary

Add an access-request lifecycle to the bundled `files_sharing` app. Persist local, email, and federated requests and folder rules in app-owned tables; expose authenticated OCS operations and narrowly scoped public pages; grant or upgrade access only through Nextcloud's share manager; and connect request events to existing Files UI, notifications, activity, email, and admin audit facilities. Recheck current share permissions at decision time and make request replacement and decisions atomic. Public pages use opaque bearer tokens, expose only the item-card fields in the specification, and never grant file-content access themselves.

## Technical Context

**Language/Version**: PHP 8.3; TypeScript and Vue 3.5 for the web UI

**Primary Dependencies**: Nextcloud 36 server APIs (`OCP\Share\IManager`, `IShare`, `IUser`, `IAvailabilityCoordinator`, `ICloudIdManager`, `OCP\Notification\IManager`, Activity, mail, files and preview APIs); existing Vue 3 and `@nextcloud/vue` stack. No new third-party dependency is needed.

**Storage**: Nextcloud-supported database through `OCP\IDBConnection` and app migrations; new request, notified-decider, rule, and lifecycle-event tables in `files_sharing`.

**Testing**: PHPUnit unit/controller/integration tests under `apps/files_sharing/tests`; Vitest component/service tests beside Vue/TypeScript source; live Nextcloud instance validation for runtime flows.

**Target Platform**: Nextcloud Server 36, on its supported PHP and database platforms.

**Project Type**: Existing multi-app web application (PHP server with Vue/TypeScript frontend).

**Performance Goals**: The specification sets no numeric latency target. Request lookup, eligibility checks, and rule matching should use indexed request/item/owner keys; rule matching should inspect only the requested node and its ancestor folders.

**Constraints**: Preserve existing share policies and share types; do not write directly to the core `share` table. Check item eligibility and decider permission before each state-changing action. Keep public bearer tokens hashed at rest, make mutations POST-only, and deny access to item contents. Do not support group-folder or external-storage nodes in this release. Public submissions are limited to 20 per source address per hour. No numeric deployment scale or availability target is stated in the spec.

**Scale/Scope**: One request per requester and item can be pending; request history and rules are instance-local. The change crosses `files_sharing`, Files link/login handling, Settings admin sharing controls, and `admin_audit`; it does not introduce a new app or change the ordinary share API contract.

## Constitution Check

The checked-in `.specify/memory/constitution.md` is the unfilled Spec Kit placeholder and defines no ratified project gates. The repository `AGENTS.md` requirements are treated as the applicable engineering gates:

- Permission checks occur in server services before mutations, not only in the UI.
- New or changed logic gets behavior-focused tests; live-instance validation is required for runtime behavior.
- New PHP files receive SPDX headers and the implementation runs `build/autoloaderchecker.sh`.
- Reuse OCP share, notification, activity, availability, mail, and database APIs rather than duplicating platform behavior.

**Gate before research**: PASS — no project-constitution violation is identified; the implementation approach follows the repository engineering requirements above.

**Gate after design**: PASS — the design keeps share policy and permissions in existing server APIs, with no unapproved dependency or separate service. The cross-app work is required by the specified entry points and audit requirement.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── access-requests.openapi.yaml
```

### Source Code (repository root)

```text
apps/files_sharing/
├── appinfo/routes.php                 # OCS and public request routes
├── appinfo/info.xml                   # expiry job registration
├── lib/AccessRequest/                 # lifecycle service, mapper, permission policy
├── lib/Controller/                    # authenticated and token-scoped controllers
├── lib/Migration/                     # request/rule/event schema
├── lib/BackgroundJob/                 # request expiration job
├── lib/Notification/                  # request notification preparation
├── lib/Activity/Providers/             # localized request activity
├── src/components/ and src/views/      # request card, form, Requests view, rules UI
├── src/public/                         # guest request/status/decision pages
└── tests/                              # service, migration, route/controller coverage

apps/files/lib/Controller/ViewController.php
    # preserve the /f/{fileId} target and provide request UI state for inaccessible items
core/Controller/LoginController.php
    # offer the same-item public request link when public requests are enabled
apps/settings/lib/Settings/Admin/Sharing.php
apps/settings/src/                        # master and feature-specific admin controls
apps/admin_audit/lib/                      # consume typed access-request audit events
```

**Structure Decision**: Keep domain persistence and behavior in `apps/files_sharing`, the existing owner of sharing routes, public-share rendering, share UI, migrations, notification, activity, and expiry jobs. Integrate at existing Files and login entry points for `/f/{fileId}` and sign-in redirects; extend the existing admin sharing settings surface; publish typed events for `admin_audit`. Avoid placing request state in the core share table or creating a standalone app.

**Implementation decision**: No maintainer discussion reference or issue-creation authorization was provided for this work. Proceed with the design recorded here: use app-owned request state and ordinary share APIs, and expose only the specified item-card metadata to people who already possess the item link. This keeps the implementation within the reviewed feature scope while leaving no new public-content access path.

**Out-of-office decision**: Nextcloud's public file-node API does not expose a last-modifier identity. When the item owner has an active out-of-office record with a configured replacement, use that replacement only if the normal current share-permission check passes. Do not infer a last modifier from unrelated share history.

## Implementation Readiness

This feature crosses sharing, Files routing, login, administrator settings, notifications, public email flows, and audit logging. The cross-app API and public metadata boundary are resolved for this implementation by the decision above; maintainers can review that scoped direction with the resulting code.
