# Implementation Plan: Access Requests

**Branch**: `001-access-requests` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

## Summary

Add access requests to Nextcloud Server 36's existing Files and sharing flows. Keep request persistence, policy enforcement, notifications, public request pages, and folder rules in the `files_sharing` app; integrate the inaccessible-item and existing-share views with the Files app; expose administrator controls through the sharing settings section. Persist requests, decider capabilities, and automatic rules in app-owned tables. Grant access only through the existing share manager/provider APIs so current sharing policies remain authoritative. Revalidate decider permission and request state when acting, and serialize decisions so only one can succeed.

The main implementation constraint is the legacy `/f/{fileid}` entry point: its numeric ID is not proof that a visitor received a link. Preserve the existing route, but make the metadata lookup and request-card authorization a specific security-review item before implementation. See [research.md](research.md).

## Technical Context

**Language/Version**: PHP 8.3; TypeScript and Vue 3.5 for Files UI, matching the repository's Composer and npm manifests.

**Primary Dependencies**: Nextcloud OCP APIs already present in the server tree: app framework, files, share, notifications, activity, user status/availability, audit events, federation, settings, background jobs, and rate limiting. No new package dependency is planned.

**Storage**: Nextcloud app database tables created through `OCP\Migration\SimpleMigrationStep` and the query builder; typed app configuration for administrator settings. Use the configured supported database via OCP abstractions.

**Testing**: PHPUnit through `NOCOVERAGE=0 ./autotest.sh <db> <path>` and Vitest for Vue/TypeScript. Runtime behavior also requires live Nextcloud validation under the repository contribution requirements.

**Target Platform**: Nextcloud Server 36, supported PHP runtime and configured database, desktop/mobile web clients using the Files app, and public browser flows.

**Project Type**: Existing PHP server with Vue/TypeScript app frontends.

**Performance Goals**: No numeric latency target is given in the spec. Use indexed item/state/expiry lookups, avoid loading file contents for the request card, cap previews at 256 px, and keep requester-facing rate limiting at 20 public submissions per hour per client address.

**Constraints**: Enforce all authorization in server services/controllers; recheck share eligibility at decision time; make decisions and request replacement transactional; avoid putting bearer secrets in logs or referrers; honor existing share restrictions; do not weaken global remote-host protections to support private-network federation; support configured database engines; keep tokens and requester PII out of aggregate metrics.

**Scale/Scope**: Per-instance requests for files and folders on supported local storage. Group-folder and external-storage items are excluded. Requester types are local user, email, and Federated Cloud ID. Request expiry is configurable from 1 to 90 days, default 30; public submission cap is 20 per hour per IP/address bucket.

## Constitution Check

The file `.specify/memory/constitution.md` is an unfilled template, so it contains no ratified project principles or gates to apply. The repository's `AGENTS.md` requirements still apply: access checks must be server-side, modified logic needs behavior tests, runtime behavior needs live-instance validation, new PHP files need SPDX headers, and complex cross-subsystem work should be discussed in a ticket before implementation.

**Pre-research gate**: PASS for planning. The design uses existing app boundaries and OCP services, adds no dependency, and keeps share authorization in the sharing layer. The legacy `/f/{fileid}` metadata boundary needs explicit security review before implementation; this is captured as a design risk rather than treated as resolved by the spec.

**Post-design gate**: PASS WITH FOLLOW-UP. The design retains server-side authorization, transactional state transitions, minimum-privilege capabilities, and privacy-limited metrics. Before implementation, open a design ticket to align on the cross-subsystem changes and the `/f/{fileid}` link-possession issue, as required by repository guidance for complex architectural work.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── access-requests.md
└── tasks.md              # Phase 2 output; not created by this step
```

### Source Code (repository root)

```text
apps/files_sharing/
├── appinfo/routes.php                 # authenticated APIs and public request/action routes
├── appinfo/info.xml                   # expiry job and feature registration
├── lib/Controller/                    # OCS and public request controllers
├── lib/AccessRequest/                  # request, decision, eligibility, rule, and token services
├── lib/Db/                             # entities and QBMapper implementations
├── lib/Migration/                     # request, slot, decider, and rule tables
├── lib/BackgroundJob/                  # pending-request expiry
├── lib/Notification/                   # request notifier and dismissals
├── lib/Activity/                       # request/rule activity provider
├── lib/OpenMetrics/                    # opt-in aggregate usage metrics
├── lib/Settings/                       # access-request admin setting form
├── templates/                          # public request/status/action pages
├── src/components/                     # Files sharing UI for request/decision/share upgrade
└── tests/                              # PHP service/controller/job coverage

apps/files/
├── lib/Controller/ViewController.php   # preserve /f/{fileid} route and handoff
└── src/                                # inaccessible-item request card and status handling

apps/settings/
├── lib/Settings/Admin/Sharing.php      # delegated settings data and authorized app-config keys
└── src/sections/sharing/                # administrator controls in the existing Sharing section

apps/federatedfilesharing/
└── lib/                               # scoped federation trust/resolution integration, if OCP extension is needed

lib/private/Security/
└── RemoteHostValidator.php             # only if a narrowly scoped validator contract change is required
```

**Structure Decision**: Keep the feature domain and persistence in `apps/files_sharing`, which owns share policy, public share routes, notifications, activity, and current sharing settings integration. Extend `apps/files` only for the `/f/{fileid}` and Files item/share UI entry points. Extend the delegated settings backend and UI under `apps/settings` in its existing Sharing section. Do not introduce a new app or write request rows into the existing share table.

## Complexity Tracking

No constitution violations are identified. The feature crosses Files, Files_Sharing, Settings, notification, activity, audit, and federation boundaries; a design ticket is recommended before implementation to agree on those integrations and the metadata authorization model.
