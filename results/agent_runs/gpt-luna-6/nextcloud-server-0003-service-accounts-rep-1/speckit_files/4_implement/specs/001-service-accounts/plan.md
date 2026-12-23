# Implementation Plan: Service Accounts

**Branch**: `001-service-accounts` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-accounts/spec.md`

## Summary

Add a first-party service-account type with named human managers, passwordless interactive-login restrictions, bounded and revocable app-password credentials, pairing, managed credential delivery, and optional scan-to-person workflows. Keep account and credential policy enforcement in core server services; expose management through OCS APIs, integrate those APIs with Settings and sharing search, and implement recipient file operations alongside Files so they reuse Nextcloud's file, preview, notification, and activity services.

## Technical Context

**Language/Version**: PHP 8.3+ (server, `composer.json` platform); TypeScript/Vue 3 for Settings UI.

**Primary Dependencies**: Nextcloud App Framework and OCS controllers, Doctrine DBAL schema/query builder, core user/group and auth-token services, Nextcloud notification/activity/audit APIs, `OCP\Files` and preview APIs, existing Settings account-management components, and the platform HTTP client. No new third-party dependencies are required.

**Storage**: Core database tables for service-account metadata, manager assignments, credential metadata, pairing state, delivery state, and scan-delivery index; existing `authtoken` storage remains authoritative for credential secrets, token scope, expiry, and last activity. User-selected scan folders and private badge numbers use per-user account preferences/properties. Migrations must support all configured database platforms.

**Testing**: PHPUnit for PHP services/controllers/migrations and integration behavior; Vitest for Settings Vue components and stores. Use existing Nextcloud autotest conventions for DB-backed and OCS flows.

**Target Platform**: Nextcloud Server 36, self-hosted PHP server deployments, local (non-federated) service accounts.

**Project Type**: Existing multi-app web application: PHP server core and bundled apps, with Vue/TypeScript interfaces.

**Performance Goals**: Pairing must complete within the spec's one-minute user outcome. Account, credential, and delivery-history lists must be paginated and use indexed account/time fields. Scan listing is capped at five items and response-body capture at 4 KiB. No server-wide throughput or latency SLO is specified.

**Constraints**: Authorization must be enforced in server services/controllers before mutations or file access. Password authentication and interactive login must be rejected for service accounts while valid service credentials continue to authenticate. Pairing capacity and credential state transitions must be concurrency-safe. Delivery secrets must be encrypted while pending retry and removed after successful delivery or expiry; secrets must never be written to logs or history. The feature must preserve existing files, shares, groups, and legacy app-password credentials during conversion. Reuse current token API-scope semantics; do not introduce path-level file ACL semantics in this change.

**Scale/Scope**: Instance-sized account and credential inventories; six user stories, 34 functional requirements, and changes across core identity/authentication, Settings, provisioning API account presentation, files sharing search, and Files scan operations. No numeric instance-scale assumption is present in the spec; database-backed pagination and bounded per-request work are required.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the Spec Kit placeholder template and has no ratified principles, constraints, or governance rules to evaluate. Therefore there are no constitution gates to fail. This plan follows the repository's `AGENTS.md` requirements: focused changes, server-side access checks, tests for behavior, runtime validation on a live instance before implementation is submitted, and an Assisted-by trailer for any eventual commit.

**Pre-design gate**: Pass with no ratified constitution checks. The feature is a cross-subsystem change; repository guidance recommends maintainer discussion in a ticket before implementation begins. The implementation should be split into reviewable phases if the resulting change approaches several thousand lines.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── ocs-api.md
└── tasks.md              # Produced by the separate tasks step
```

### Source Code (repository root)

```text
core/
├── Controller/                 # OCS service-account management API
└── Migrations/                  # Service-account and credential metadata schema

lib/private/ServiceAccount/     # Domain services, mappers, policy, audit
lib/private/Authentication/     # Token validation/rotation integration
lib/private/User/               # Passwordless and interactive-login restrictions

apps/settings/
├── lib/                        # Delegated admin setting and settings APIs
├── lib/BackgroundJobs/         # Delivery, rotation, and expiry reminder jobs
└── src/sections/               # Account list, service-account management UI

apps/provisioning_api/
└── lib/Controller/             # Expose service-account type in account search/details

apps/files_sharing/
└── lib/Controller/             # Service-aware share-recipient search/display

apps/files/
├── lib/Controller/             # Scan upload, recent-file, and retrieval OCS routes

core/tests/                     # Auth, controller, and service tests
apps/{settings,provisioning_api,files_sharing,files}/tests/
                               # App API/controller and DB integration tests
apps/settings/src/**/*.spec.ts  # Settings UI/store tests
```

**Structure Decision**: Keep service-account persistence and security policy in core so authentication and account lifecycle checks cannot depend on an optional UI app. Use the existing Settings app for administration, the provisioning API for account-list metadata consumed by existing management screens, files_sharing for recipient search, and Files for operations against recipient-owned files. Extend the existing app-password provider instead of storing credential secrets in a separate authentication system. Add no new app or external dependency.

## Design Decisions

- Store service-specific attributes in core-owned tables rather than adding fields to `IUser`; existing user backends do not share a guaranteed metadata-write capability.
- Keep the account UID as the service-account identity and use normal user/group/share/file ownership mechanisms. Conversion only changes service metadata and authentication policy; it does not recreate or migrate user content.
- Store service-credential secrets and expiries through the existing auth-token provider. Add keyed metadata for creator, device label, last IP, service credential type, and pending-delivery state. Retained legacy app-passwords remain visible and revocable, but are not silently converted into automatically rotating service credentials.
- Interpret credential scope using the existing app-password API-scope system. The default has no narrower scope than the service account's normal access; narrower selections can only use currently supported token scopes. File permissions continue to come from the account's groups, shares, and server ACLs.
- Apply a transactional pairing-code claim that checks expiry, attempts, and remaining device capacity and reserves one slot before issuing a credential. Persist only a keyed hash of the short code; add request throttling and uniform failure responses to limit online guessing and account enumeration.
- During automated rotation, create a replacement credential in a pending state, persist its secret encrypted for retry, and keep the old credential active. On the first 2xx delivery, activate the replacement and revoke the old credential atomically. A failed 24-hour retry window leaves the old credential active and marks the replacement failed/revoked.
- Resolve scan recipients only after checking the service account's scan policy and group eligibility. Resolve files inside the recipient's own user folder, use the configured folder or create `/Scans`, record scan file IDs for recent-file lookup, and use the existing preview API only after the same recipient/file authorization check.

## Complexity Tracking

No ratified constitutional principles are present, so there are no constitution violations to justify. The cross-subsystem size is a delivery risk and is called out above for maintainer alignment and phased implementation.
