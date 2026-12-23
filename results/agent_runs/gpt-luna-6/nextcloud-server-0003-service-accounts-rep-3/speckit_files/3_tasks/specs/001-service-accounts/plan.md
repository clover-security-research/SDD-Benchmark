# Implementation Plan: Service Accounts

**Branch**: `001-service-accounts` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-accounts/spec.md`

## Summary

Add managed, non-personal local accounts that remain ordinary Nextcloud sharing and file owners, while blocking interactive sign-in and password recovery. Use Nextcloud's existing authentication-token provider for scoped, expiring credentials, and persist service-specific ownership, pairing, delivery, badge, and scan settings in a dedicated bundled `service_accounts` app. Add small core integration points for account classification and password-based authentication policy; keep the feature APIs, settings UI, scheduled jobs, notifications, and scan operations in the app.

## Technical Context

**Language/Version**: PHP 8.4+ and TypeScript/Vue 3, following this checkout's composer and frontend toolchain

**Primary Dependencies**: Nextcloud AppFramework, OCP user/group/config/database/filesystem/authentication/notification APIs, existing `OC\Authentication\Token\IProvider`, Vue 3 settings components; no new external package

**Storage**: Nextcloud configured database through `IDBConnection` and app migrations; existing `authtoken` records remain the credential authority for secret hashes, scope, expiry, and last activity; core per-user config stores the durable service-account marker used by core authentication checks

**Testing**: PHPUnit app/core unit and integration tests, existing Playwright account-management coverage where UI flows are added, plus live-instance validation described in [quickstart.md](quickstart.md)

**Target Platform**: Self-hosted Nextcloud Server, local accounts and configured database/filesystem backends

**Project Type**: PHP server with bundled Vue web application and OCS API

**Performance Goals**: Scan upload to recipient storage and recent-scan visibility within the specified 10 seconds; recent-scan queries return at most five files; authentication and pairing checks remain bounded and indexed

**Constraints**: Enforce authorization server side; preserve existing token rows during conversion; never store raw credential or pairing secrets; keep the former credential active until automatic replacement delivery succeeds; restrict delivery destinations against SSRF; do not expose badge numbers, recipient identities, or file paths in logs or unauthorized responses

**Scale/Scope**: Multiple service accounts and credentials per instance; 1–50 paired devices per code; one delivery destination per account; selected group recipient policy; recent list limited to five scans

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the Spec Kit placeholder text and no ratified principles, constraints, or governance rules. There are no constitution-defined gates to fail. The repository's contribution requirements still apply: add behavioral tests, validate runtime changes on a live Nextcloud instance, use existing APIs, check access before each operation, and run `build/autoloaderchecker.sh` for any new PHP file.

**Gate result**: Pass; no ratified constitution requirements are available to evaluate.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── ocs-api.yaml
│   └── delivery-callback.md
└── tasks.md              # Phase 2 output; not created by this plan
```

### Source Code (repository root)

```text
apps/service_accounts/                 # New bundled app: domain API, persistence, UI, jobs
├── appinfo/
├── lib/
│   ├── Activity/
│   ├── BackgroundJob/
│   ├── Controller/
│   ├── Db/
│   ├── Listener/
│   ├── Notification/
│   ├── Service/
│   └── Settings/
├── src/
│   ├── components/
│   ├── store/
│   └── views/
└── tests/

core/
├── AppInfo/Application.php            # Register core account/login integration
├── Controller/                         # Reject password reset for service accounts
├── Listener/                           # Authentication policy hooks if required
├── Sharing/Recipient/                  # Mark search results as service accounts
└── tests/

apps/settings/
├── lib/Controller/                     # Account management/profile integration
├── src/sections/account-management/    # Service-account listing and administration
└── tests/

apps/files/
├── lib/Controller/                     # Only if existing file APIs need shared scan support
└── tests/

tests/                                  # Core authentication and sharing regressions
```

**Structure Decision**: Put the feature's tables, manager APIs, credential lifecycle, pairing, delivery jobs, recipient policy, scan OCS endpoints, notifications, activity provider, and management UI in a new shipped `service_accounts` app. Keep service classification and the password-vs-token login distinction in core so turning off the app cannot accidentally restore interactive sign-in. Integrate with settings and existing sharing search instead of introducing a second user or file store. Scans are written under the recipient's own files using `IRootFolder` and existing file abstractions.

## Design Decisions

- Persist the service-account marker in core-owned per-user configuration and expose it through a core service used by login, password-reset, account-list, and sharing paths. Keep manager assignments and feature-specific policy in app tables.
- Treat the instance service-account switch as a master gate: when disabled, block creation/conversion and reject all service-account token authentication while retaining stored account/token data. Re-enabling restores only still-enabled accounts and unrevoked, unexpired credentials.
- Allow service-account tokens only on non-interactive API/DAV authentication paths. Reject password, browser-session, device-login, SSO, and password-reset flows even when a valid service token is presented, and invalidate existing temporary browser/session tokens on conversion.
- Create service credentials through `IProvider::generateToken` with a null account password, explicit scopes, and an expiry. `Session::loginWithToken` already completes token authentication without rechecking a user's interactive password. Continue to enumerate legacy `authtoken` records so conversion preserves existing integrations.
- Keep token-provider expiry and scope as the authentication source of truth. Add an app credential metadata row keyed by token ID for creator, paired device, and last IP; derive token last use, name, scope, and expiry from the existing token object.
- Use a second staged credential for automatic delivery. Revoke the previous credential only after a successful delivery response; retries retain it. For integration-initiated rotation, extend the core token rotation operation to atomically replace the secret and set expiry to now plus the credential's stored lifetime, then return the new secret once.
- Store only a keyed hash of each pairing code. Consume attempts and device capacity in a transaction that locks the code row, so concurrent requests cannot exceed limits.
- Enforce scan scope, service-account enabled state, selected recipient policy, and destination-folder ownership in the controller/service before filesystem access. Do not impersonate the recipient or return paths/files outside their selected Scans folder.
- Accept only HTTPS delivery destinations and validate resolved addresses on each attempt, rejecting loopback, private, link-local, and reserved targets; do not follow redirects. Encrypt destination configuration at rest and redact secrets from delivery history.

## Complexity and Maintainer Alignment

This feature crosses core authentication and password recovery, token inventory, account management, sharing search, profile data, file access, notifications, scheduled delivery, and audit. The repository guidelines recommend a maintainer discussion ticket before implementing work of this size. Use this plan as the concrete proposal for that discussion before Phase 2 implementation; do not split the feature into unrelated repositories or change the public user abstraction without maintainers confirming the extension point.

## Complexity Tracking

No constitution violations are identified. The multi-component structure is required by the feature's core-authentication and recipient-owned-file requirements; it is documented here for maintainers to confirm before implementation.
