# Implementation Plan: Add from Link and Folder Feeds

**Branch**: `001-link-import-feeds` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-link-import-feeds/spec.md`

## Summary

Add one-time remote-file imports and managed folder feeds to the Nextcloud 36 Files app. Use authenticated OCS endpoints for member and administrator actions, a narrowly scoped anonymous trigger endpoint for external systems, persistent app data and background jobs for transfers, and the ordinary Files APIs for writes so quotas, locks, sharing, trash, and versioning retain their standard behavior. All source fetches pass through a feature policy that validates every URL and redirect, applies administrator-approved internal-host rules, streams with enforced byte limits, and scopes credentials to the original origin.

## Technical Context

**Language/Version**: PHP 8.3; TypeScript and Vue 3 for the Files UI

**Primary Dependencies**: Nextcloud 36 OCP APIs already used by the server: AppFramework OCS controllers and ORM, `IClientService`, `IJobList`, `IRootFolder`, `ICrypto`, notifications, activity, and audit events; a request-scoped approved-host option in the core HTTP client; existing Files frontend packages and Vite/Vitest toolchain. No new package dependency is planned.

**Storage**: Nextcloud database through app ORM entities/repositories and app migrations; files through `IRootFolder`/`Folder`/`File` APIs; source URLs, credentials, signing secrets, and trigger tokens encrypted with `ICrypto`; temporary response data staged in a temporary file before publishing.

**Testing**: PHPUnit under `apps/files/tests` and core client tests under `tests/lib/Http/Client`; Vitest under `apps/files/src`; manual validation on a live Nextcloud 36 instance with cron/background processing enabled and a controlled HTTP source.

**Target Platform**: Nextcloud Server 36, PHP 8.3, supported SQL backends, and the standard Files folder view.

**Project Type**: Existing full-stack server application (`apps/files`) with PHP server code and Vue/TypeScript UI.

**Performance Goals**: Keep transfer work out of request handlers; stream rather than buffer file bodies; enforce size and daily-budget limits while bytes arrive; allow no more than 30 trigger requests per feed per rolling minute; keep due-feed dispatch and per-run work bounded.

**Constraints**: Permission and public-share checks are server-side on every member endpoint. Network destination validation applies to initial URLs, redirects, and trigger-supplied URLs. Do not weaken the instance-wide remote-host or DNS-rebinding protections to allow selected internal hosts. Never expose source URLs, credentials, or signing secrets in UI readbacks, notifications, activity, audit events, or logs. Writes must use ordinary Files APIs. Group folders and external-storage mounts are excluded for feed creation in this release.

**Scale/Scope**: One file per import/feed; folder-scoped feed management; scheduled, manual, and external-trigger runs; per-user transfer accounting; instance-wide administrator controls. Initial deployment is within the bundled Files app and its existing runtime integrations.

## Constitution Check

The checked-in `.specify/memory/constitution.md` is the unfilled Spec Kit template: its principles and governance sections contain placeholders and define no enforceable project-specific gates. There are no constitution gates to fail. The repository contribution instructions still apply: cover changed runtime logic with behavior tests, verify access control on the server, test runtime behavior on a live instance, and run `build/autoloaderchecker.sh` if implementation adds PHP files. The feature's security-sensitive outbound-fetch policy needs focused review before implementation.

**Gate result**: Pass; no operative constitution requirements were available to evaluate. Recheck after design: Pass, with the same limitation.

## Project Structure

### Documentation (this feature)

```text
specs/001-link-import-feeds/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── feeds-api.md
```

### Source Code (repository root)

```text
lib/public/Http/Client/
└── IClient.php                 # document request-scoped approved local host option
lib/private/Http/Client/
├── Client.php                  # apply allowlist to original and redirected hosts
├── ClientService.php           # keep DNS middleware available for forced pinning
└── DnsPinMiddleware.php        # resolve and pin approved private destinations

apps/files/
├── appinfo/
│   ├── info.xml                 # register queued/scheduled jobs and app metadata
│   └── routes.php               # OCS routes and anonymous trigger route
├── lib/
│   ├── Activity/                # folder feed activity provider/settings
│   ├── AppInfo/                 # event/job/notifier registrations
│   ├── BackgroundJob/           # import, feed-run, and due-feed dispatch jobs
│   ├── Controller/              # member OCS, admin OCS, and trigger controllers
│   ├── Db/                      # import, feed, run, and usage entities/repositories
│   ├── Listener/                # file/user lifecycle cleanup and pause handling
│   ├── Migration/               # persisted schema
│   ├── Notification/            # user notification integration
│   ├── Service/                 # authorization, fetch safety, scheduling, quota, lifecycle
│   └── Settings/                # administrator settings entry point
├── src/
│   ├── newMenu/                 # Add from Link folder action
│   ├── components/              # import and feed management dialogs/panels
│   ├── services/                # OCS client methods
│   └── views/                   # feed list and admin settings UI
└── tests/
    ├── BackgroundJob/
    ├── Controller/
    ├── Db/
    ├── Listener/
    └── Service/

tests/lib/Http/Client/
├── ClientTest.php               # approved-host initial/redirect policy
└── DnsPinMiddlewareTest.php     # local destination resolution and pinning
```

Frontend unit tests should be colocated with the new `src` modules using the existing `*.spec.ts` convention.

**Structure Decision**: Extend `apps/files`, which owns the folder action menu and file lifecycle integrations, and make a narrow core HTTP-client extension so the feature can allow administrator-approved internal destinations without disabling DNS pinning or global host checks. Keep feature persistence and policy in Files services and repositories. A new standalone app would add an unnecessary cross-app interface for a feature whose user-facing entry point and file lifecycle are owned by Files.

## Design Decisions

- Use OCS for authenticated member and administrator APIs, with a separate POST trigger route that accepts no Nextcloud session and is protected by a high-entropy opaque feed token, per-feed rate limiting, and an optional timestamped HMAC signature.
- Register the import action in the standard Files new-file menu and exercise it in each folder context that reuses that menu, including the embedded picker. Hide it for public shares, unsupported mounts, or users without create permission; repeat each restriction in the backend.
- Store feeds against stable folder and managed-file IDs rather than paths. Re-resolve both nodes and verify containment and current permissions immediately before every write.
- Run imports and feed fetches as queued jobs. A timed dispatcher enqueues due feeds; a transactional active-run claim prevents overlap. The first feed run is queued immediately after creation.
- Stream responses into a bounded temporary file, reject announced sizes above limits before reading the body, stop on actual size/budget overflow, and only publish a complete response. Compare content before writing an existing file. Use `Folder::getNonExistingName()` for one-time import name conflicts.
- Use `IClientService` for outbound HTTP with bounded timeouts and redirects. Add a request-scoped `nextcloud.allowed_local_hosts` option to the public client contract and core client implementation. The Files fetch service supplies only normalized administrator-approved patterns; core URL/redirect checks and DNS pinning permit private addresses only when the destination hostname matches those patterns, and pin the resolved addresses. Force pinning for this option even when instance-wide DNS pinning is disabled. Never set a global local-address override. Source URLs, credentials, signing secrets, and trigger capability tokens are encrypted at rest; credentials are sent only to the original origin.
- Store schedule wall-time and IANA time zone for daily/weekly feeds; derive each due timestamp in UTC so daylight-saving changes do not shift the selected local wall time. Use UTC day buckets for daily transfer budgets.
- Persist actual transfer usage by responsible user. Atomically reserve known-size transfers before fetch; for unknown size, reserve the remaining budget and release unused reservation on completion. Enforce bytes while streaming so concurrent work cannot exceed a finite budget.
- Write feed content through the standard file node stream/API in the folder owner's storage context to retain owner quota, file locks, versions, sharing, and ordinary file events. A content hash comparison avoids creating a new version for unchanged content; the transfer budget remains attributed to the responsible user.
- Encrypt source URLs, credentials, signing secrets, and trigger capability tokens with `ICrypto`; expose only the normalized source host and credential/signature configured flags in list/read APIs, plus the trigger URL to authorized folder managers. An optional signature is HMAC-SHA-256 over the request timestamp, newline, and raw JSON body; reject timestamps outside five minutes and compare signatures in constant time. Trigger request rate limits are enforced atomically per feed over a rolling 60-second window.
- Use existing Files notification, activity, audit, admin-settings, and file-event integrations. Audit and activity store action type, actor, feed/run IDs, and safe outcome metadata only.

