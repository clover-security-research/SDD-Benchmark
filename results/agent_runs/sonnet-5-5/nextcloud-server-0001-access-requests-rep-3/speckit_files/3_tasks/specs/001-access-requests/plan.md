# Implementation Plan: Access Requests for Files and Folders

**Branch**: `001-access-requests` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

## Summary

Replace the `/f/{fileid}` "not found" dead end with an access-request flow, built inside the existing `files_sharing` app (no new app), with small hooks in `files` (`ViewController::showFile`) and `core` (login page link). A new `OCA\Files_Sharing\AccessRequest` namespace holds the request/rule entities, mappers, a decision service, a federated profile fetcher and the controllers. Approval goes through the existing `OCP\Share\IManager::createShare` as the item owner, so all sharing policies apply unchanged. Deciders are notified through `INotifier`, `IMailer` and Activity. Email decisions use per-decider, per-purpose hashed credentials and a GET-confirm / POST-apply split. Research decisions are in [research.md](./research.md).

## Technical Context

**Language/Version**: PHP 8.2+ (server `lib/`, `strict_types`), TypeScript + Vue 3 for UI

**Primary Dependencies**: Nextcloud server APIs only: `OCP\Share\IManager`, `OCP\Notification`, `OCP\Activity`, `OCP\Mail\IMailer`, `OCP\Http\Client\IClientService`, `OCP\IUserMountCache`, `OCP\AppFramework` rate-limit and brute-force attributes, `OCP\Config\Lexicon`, `@nextcloud/vue`, `@nextcloud/files`. No new third-party packages.

**Storage**: Three new tables via a `files_sharing` migration (`share_access_requests`, `share_access_tokens`, `share_access_rules`); admin settings via `ConfigLexicon` app config. Stored avatar is a bounded, re-encoded image blob/path under appdata. See [data-model.md](./data-model.md).

**Testing**: PHPUnit (`apps/files_sharing/tests/...`, run via `NOCOVERAGE=0 ./autotest.sh sqlite|pgsql <path>`), Vitest for Vue components (`*.spec.ts`), Behat integration scenarios under `build/integration/sharing_features` for the public/e-mail flows.

**Target Platform**: Nextcloud 36 server (Linux, sqlite/mysql/pgsql/oracle)

**Project Type**: Web application inside the existing monolith (PHP backend + Vue frontend in an existing app)

**Performance Goals**: Card/status endpoints under typical page-load times; one indexed lookup per view; no outgoing calls on view (federated profile fetched once at submit).

**Constraints**: Federated lookup bounded (5 s total, 3 redirects, 256 KiB avatar, image re-encoded); no SSRF to unlisted private addresses; decisions atomic; no state change on GET; schema must work on all supported DBs.

**Scale/Scope**: Per-request fan-out to deciders (owner plus all holders of Share permission; computed via `IManager` share lookups, bounded by a configurable cap of 50 notified deciders, others can still decide in the sidebar).

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template: no project principles are ratified, so there are no formal gates. The binding rules are therefore taken from `AGENTS.md`/`CLAUDE.md`:

| Rule | Status |
|------|--------|
| Conventional commits, `Assisted-by` trailer, no `Signed-off-by` | Applies at implementation/commit time |
| Tests for every logic change | PASS: tests planned per component (see quickstart) |
| Access checks run before the guarded operation, never UI-only | PASS: decider check in `DecisionService` before share creation, repeated at decision time |
| Wire up in every context (login page, public page, sidebar, Smart-Picker-type embeds) | PASS: card is a standalone page; the sidebar and login hooks are listed in Structure |
| New PHP files: SPDX header + `build/autoloaderchecker.sh` | Planned task |
| Single concern / PR size warning | WARN: feature is large (est. several thousand lines). Recommend splitting into PRs: (1) schema + service + local flow, (2) email/credential flow, (3) public/federated, (4) rules, (5) admin/audit/metrics. A discussion ticket before implementation is also recommended (touches core login, files, sharing, federation) |
| Security-sensitive code needs human verification | Flagged in quickstart |

Post-design re-check: no violations; no Complexity Tracking entries needed.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-endpoints.md
│   └── events-and-notifications.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/files_sharing/
├── appinfo/
│   ├── info.xml                      # register activity provider/setting, background job, admin settings section
│   └── routes.php                    # AccessRequest routes
├── lib/
│   ├── AccessRequest/
│   │   ├── AccessRequest.php, AccessRequestMapper.php          # entity + QBMapper
│   │   ├── AccessToken.php, AccessTokenMapper.php
│   │   ├── AutoApproveRule.php, AutoApproveRuleMapper.php
│   │   ├── Level.php                                           # enum view|edit|edit_share -> permission bits
│   │   ├── DeciderResolver.php                                 # owner + Share-permission holders + OOO fallback
│   │   ├── DecisionService.php                                 # approve/decline/withdraw/expire, atomic claim
│   │   ├── RequestService.php                                  # create/replace, cool-down, rules, verification
│   │   ├── CardBuilder.php                                     # read-only item card (path hidden for anonymous)
│   │   ├── FederatedProfileFetcher.php                         # bounded, SSRF-safe lookup
│   │   ├── TrustedLookupHosts.php                              # admin allow-list (CIDR / host suffix)
│   │   ├── Mailer.php                                          # request/decision/confirm/expiry emails
│   │   └── Event/                                              # typed events consumed by Activity + admin_audit
│   ├── Controller/
│   │   ├── AccessRequestController.php   # card, create, withdraw, status (session + status-token)
│   │   ├── AccessRequestDecisionController.php   # email decide: GET confirm, POST apply
│   │   ├── AccessRequestOCSController.php        # sidebar list, decide, rules (OCS)
│   │   └── AccessRequestPreviewController.php    # throttled 256px thumbnail
│   ├── Activity/Providers/AccessRequests.php (+ Settings)
│   ├── BackgroundJob/ExpireAccessRequestsJob.php
│   ├── Config/ConfigLexicon.php                  # new keys
│   ├── Migration/Version36000Date2026122400000.php
│   ├── Notification/Notifier.php                 # extended for access_request objects
│   ├── OpenMetrics/                              # opt-in metrics
│   └── Settings/Admin.php (or extend sharing admin form)
├── src/
│   ├── access-request.ts, views/AccessRequestCard.vue, AccessRequestStatus.vue
│   ├── views/SharingRequests*.vue                # sidebar Requests + Rules section
│   └── components/SharingEntrySimple "Request edit access" action
├── templates/access-request/{card,decide-confirm,status}.php, mail templates
└── tests/{AccessRequest,Controller,BackgroundJob,Migration}/...  + src/**/*.spec.ts
apps/files/lib/Controller/ViewController.php  # showFile: inaccessible-but-existing -> request page
core/Controller/LoginController.php + login template/initial state  # "Request access" link for /f/ targets
apps/admin_audit/lib/Listener/SharingEventListener.php (+ Actions/Sharing.php)  # audit lines
apps/settings/src/components/AdminSettingsSharingForm.vue  # admin UI (or files_sharing admin section)
build/integration/sharing_features/access_requests.feature
```

**Structure Decision**: Everything lives in `apps/files_sharing` (spec assumption: no new app), following its existing `lib/Controller`, `lib/Listener`, `lib/Migration`, `src/` and `tests/` layout. Only two thin hooks outside it: `files` ViewController and the core login page.

## Complexity Tracking

No constitution violations. The only notable complexity is the credential model (separate hashed tokens per decider and for the requester), required by FR-020; a single shared token was rejected in research.
