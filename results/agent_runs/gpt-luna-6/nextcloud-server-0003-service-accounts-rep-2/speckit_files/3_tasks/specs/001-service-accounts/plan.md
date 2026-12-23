# Implementation Plan: Service Accounts

**Branch**: `001-service-accounts` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-accounts/spec.md`

## Summary

Add service accounts as a governed account type while keeping them compatible with Nextcloud's existing user, group, files, and sharing identity. A new core-owned UID registry and `OCP\User\IServiceAccountManager` contract let authentication enforce the account type without depending on an optional app or changing `IUser`. A bundled `service_accounts` app owns service metadata, manager permissions, service-token metadata, pairing, delivery, Scan to me, policy UI, and scheduled work. Existing Settings and Files Sharing surfaces expose the Service identity, and recipient files are accessed through public Files APIs. The complete route and authorization contract is in [contracts/service-accounts-ocs.md](contracts/service-accounts-ocs.md).

## Technical Context

**Language/Version**: PHP 8.3; Vue 3 and TypeScript/JavaScript for browser UI

**Primary Dependencies**: Nextcloud OCP/OC APIs and AppFramework; existing authentication token provider and token scopes; `OCP\Files` APIs; `OCP\Group` APIs; `OCP\Notification`; Nextcloud HTTP client; no new Composer dependency

**Storage**: Nextcloud database schema migrations and app-owned tables; existing `authtoken` records remain authoritative for credential authentication, scopes, expiry, and revocation

**Testing**: PHPUnit for PHP services, controllers, migrations, and background jobs; Vitest for Vue/TypeScript components; live Nextcloud validation for runtime behavior

**Target Platform**: Nextcloud Server PHP web process, OCS endpoints, bundled settings/sharing/files applications, and Nextcloud background-job runner

**Project Type**: Existing PHP monolith with bundled apps and Vue frontends

**Performance Goals**: No new instance-wide throughput target is specified. Keep manager lists paginated, bound Scan to me results to five files, keep pairing and credential checks synchronous, and perform outbound delivery/retries in queued background jobs.

**Constraints**: Preserve ordinary `IUser` identity and group/share/file behavior; add a core-owned UID registry so auth enforcement does not depend on an app; reject password and interactive login for service accounts while preserving token login; enforce authorization server-side on every mutation and scan request; never persist a plaintext usable credential; use a bounded response excerpt (maximum 4 KB) and bounded scan listing; ship upgrade-safe core and app schema migrations; defaults are enabled service accounts, 90-day maximum token lifetime, and all users eligible as managers unless policy narrows eligibility.

**Scale/Scope**: One new first-party app plus targeted integration changes in core authentication, Settings account management, Files Sharing search, and Files APIs. The feature spans seven user stories and is a cross-subsystem change.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the unfilled Spec Kit template, so it defines no ratified project-specific principles or gates. No constitution violations are identified. The repository guidance supplies the applicable constraints: add behavior tests for changed logic, validate runtime behavior on a live instance, keep authorization checks server-side, and use existing OCP abstractions. Those constraints are reflected in this plan and quickstart.

**Gate before research**: PASS — no ratified constitution gates to fail; requirements have been mapped to existing platform boundaries.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── service-accounts-ocs.md
```

### Source Code (repository root)

```text
apps/service_accounts/
├── appinfo/                 # App metadata, routes, background-job registration
├── lib/AppInfo/             # Application wiring and event listeners
├── lib/Controller/          # Management, pairing, delivery, and scan OCS endpoints
├── lib/Service/             # Authorization, account, credential, pairing, delivery, scan policies
├── lib/Db/                  # Entities and mappers for app-owned records
├── lib/Migration/           # Additive app schema migrations
├── lib/BackgroundJob/       # Expiry/review notices, token rotation, delivery retries
├── lib/Notification/        # Manager-facing notification implementation
├── src/                     # Account-management and personal badge/folder UI
└── tests/                   # PHPUnit and frontend behavior tests

lib/public/User/              # IServiceAccountManager contract used by core and bundled app
lib/private/User/             # UID-based account registry, auth guard, and password clearing
lib/private/Authentication/   # Service-token password-independent validation integration
core/Migrations/              # Core registry and token-flag schema migrations
apps/settings/               # Account-management view, delegation/settings, password/reset guards
apps/files_sharing/           # Sharee response and Service badge rendering
apps/files/                   # Scan-to-me activity attribution and existing Files API integration
```

**Structure Decision**: Keep only the account-type registry and authentication behavior in core so login enforcement remains available independently of app UI. Own feature-specific metadata, policy, controllers, notifications, and jobs in a new bundled `apps/service_accounts` app. Integrate with existing Settings and Files Sharing surfaces instead of duplicating them. Scan data stays in recipient-owned files and uses `IRootFolder::getUserFolder()` and `OCP\Files` nodes.

## Complexity Tracking

No constitution violation requires justification. This is a deliberately cross-subsystem feature; before implementation, repository guidance recommends aligning with maintainers in a ticket because authentication compatibility, retained app passwords, and cross-user scan privacy require architectural agreement.

## Post-Design Constitution Check

PASS — the design uses the existing Nextcloud app and OCP abstractions, keeps access checks in backend services/controllers, describes behavior tests for security-sensitive paths, and introduces no external dependencies. The cross-subsystem scope is documented above for maintainers to split or approve before implementation.
