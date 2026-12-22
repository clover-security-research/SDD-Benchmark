---
description: "Implementation tasks for Shared Build Links"
---

# Tasks: Shared Build Links

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/shared-build-links.md) and [quickstart](quickstart.md).

Paths are repository-relative. New class and resource names below are implementation targets. [P] marks work on distinct files that can proceed together once the listed prerequisites are complete. Run the independent checks at each story checkpoint.

## Phase 1 — Setup

- [ ] T001 Prepare the existing Maven reactor with JDK 21 or 25 using `CONTRIBUTING.md` and the baseline build in `specs/001-shared-build-links/quickstart.md`. Prepare the disposable controller and add optional test plugins and receiver fixtures as their stories require.

## Phase 2 — Foundational prerequisites

- [ ] T002 [P] Implement versioned atomic XmlFile persistence and startup index rebuild in `core/src/main/java/jenkins/share/ShareStore.java`, with per-share atomic updates. Implement `data-model.md` fields `Share.non-secret ID`, `Share.secret digest`, `Share.source`, `Share.creator user ID`, `Share.display name snapshot`, `Share.label`, `Share.section set`, `Share.issued and last-extended times`, `Share.effective expiry`, `Share.revocation actor/time`, `Share.cap` and `Share.view/download counters`.
- [ ] T003 [P] Implement controller settings and install defaults in `core/src/main/java/jenkins/share/ShareConfiguration.java` and `core/src/main/java/jenkins/install/InstallState.java`. Implement `data-model.md` fields `Sharing policy.global enabled flag`, `Sharing policy.maximum days`, `Sharing policy.section flags`, `Sharing policy.Read implication` and `Sharing policy.approved destinations`. Preserve explicit settings, default upgrades off and implement the 2.545 fresh-install default.
- [ ] T004 After T002, implement `data-model.md` fields `Build identity.stable job ID`, `Build identity.current job full name` and `Build identity.build number` in `core/src/main/java/jenkins/share/BuildIdentity.java` and `core/src/main/java/jenkins/share/ShareLifecycleListener.java`. Handle copies, replacements, ancestor moves, source deletion and startup reconciliation. Expose lifecycle notifications for related edges and dependent work.
- [ ] T005 After T003, register Run/Share in `core/src/main/java/hudson/model/Run.java` and implement shared creator and management permission checks plus inherited policy evaluation in `core/src/main/java/jenkins/share/SharePolicy.java` and `core/src/main/java/jenkins/share/ShareJobProperty.java`. Implement `data-model.md` fields `Sharing policy.disable flag` and `Sharing policy.approved rerun parameters`, with optional folder policy integration.
- [ ] T006 After T004–T005, implement per-request source and section resolution in `core/src/main/java/jenkins/share/ShareAccess.java`, including contract 404/410 semantics, reversible suspension and live content availability. Use the same guard for HTML, JSON and every direct holder action. Implement request-time maximum lifetime enforcement for `data-model.md` field `Share.effective expiry`.
- [ ] T007 Implement the audit extension and sanitized logging in `core/src/main/java/jenkins/share/ShareAuditEvent.java` and `core/src/main/java/jenkins/share/ShareAuditListener.java`. Implement `data-model.md` fields `Audit event.operation`, `Audit event.time`, `Audit event.actor`, `Audit event.non-secret ID`, `Audit event.job/build`, `Audit event.sharer`, `Audit event.sections` and `Audit event.sanitized outcome`. Provide hooks for committed INFO events and FINE usage events.

## Phase 3 — US1 Share a build with an external recipient (P1)

**Goal** — Create and copy an expiring build-scoped URL and open it signed out.

**Independent test** — With anonymous Job/Read disabled, open Summary + Console and Summary + Tests links to the same build in both orders. Compare HTML, JSON and direct section requests on both origins, check console masking and polling, and verify permission and validation parity across dialog, REST, CLI and Pipeline.

- [ ] T008 [P] [US1] Implement atomic authorized creation in `core/src/main/java/jenkins/share/ShareCreationService.java` using `data-model.md` fields `Share.label`, `Share.section set`, `Share.issued and last-extended times`, `Share.effective expiry` and `Share.cap`. Generate high-entropy credentials and return the initial URL using the configured resource root or main root. Emit committed creation audit.
- [ ] T009 [P] [US1] Wire the narrow share route and response headers in `core/src/main/java/jenkins/share/SharedBuildRootAction.java`, `core/src/main/java/jenkins/security/ResourceDomainFilter.java` and `core/src/main/java/jenkins/security/ResourceDomainRootAction.java`. Resolve against T006 before dispatch and keep unrelated routes isolated.
- [ ] T010 [P] [US1] Implement explicit Summary, bounded annotated console, equivalently masked console text and optional typed JUnit projection in `core/src/main/java/jenkins/share/SharedBuildProjection.java` and `core/src/main/java/jenkins/share/SharedTestProvider.java`.
- [ ] T011 [US1] After T008, implement the authenticated build creation POST and conditional Share action in `core/src/main/java/jenkins/share/BuildShareAction.java`. Wire sidebar and overflow entries and a copyable creation dialog with descriptive unchecked optional selections in `core/src/main/resources/hudson/model/Run/index.jelly` and `core/src/main/resources/jenkins/share/BuildShareAction/index.jelly`.
- [ ] T012 [P] [US1] After T008, implement the CLI contract in `core/src/main/java/hudson/cli/ShareBuildCommand.java` and verify the authenticated Pipeline transport and URL capture documented in `specs/001-shared-build-links/quickstart.md`.
- [ ] T013 [US1] After T009–T010, expose guarded holder HTML, Console, Tests and status JSON in `core/src/main/java/jenkins/share/SharedBuildPage.java` and `core/src/main/resources/jenkins/share/SharedBuildPage/index.jelly`. Use local assets, scoped DTOs and section links. Count authorized page views atomically and log at FINE.
- [ ] T014 [US1] After T013, wire bounded status and console cursor polling in `src/main/js/pages/shared-build.js` and `core/src/main/resources/jenkins/share/SharedBuildPage/index.jelly`, polling every five seconds while running and stopping on completion.

## Phase 4 — US2 Govern access to shared builds (P1)

**Goal** — Manage links through build, job and controller scopes and enforce lifecycle changes at the next request.

**Independent test** — Create a live link, remove its creator, verify continued access, then revoke through the job list and verify 410 on previously viewed routes. Repeat with disable/re-enable, section toggles, restarts, move/rename and deletion. Check individual and bulk permissions and expiry shortening.

- [ ] T015 [P] [US2] Implement atomic extension, revocation and maximum reduction in `core/src/main/java/jenkins/share/ShareManagementService.java` with T002 and T007. Apply `data-model.md` fields `Share.issued and last-extended times`, `Share.effective expiry`, `Share.revocation actor/time` and `Share.view/download counters`. Enforce creator, job and controller mutation scopes and preserve audit history.
- [ ] T016 [P] [US2] Expose controller settings and job/folder policy configuration in `core/src/main/resources/jenkins/share/ShareConfiguration/config.jelly` and `core/src/main/resources/jenkins/share/ShareJobProperty/config.jelly`, with folder options through the optional adapter.
- [ ] T017 [US2] After T011 and T015, add the build live-link list, extend and revoke POSTs and Share again flow in `core/src/main/java/jenkins/share/BuildShareAction.java` and `core/src/main/resources/jenkins/share/BuildShareAction/index.jelly`. Use T008 for a fresh link and current validation.
- [ ] T018 [P] [US2] After T015, implement job live-link and controller retained-link lists, controller filters and authorized individual/bulk POST revocation in `core/src/main/java/jenkins/share/JobShareAction.java`, `core/src/main/java/jenkins/share/ShareManagementLink.java`, `core/src/main/resources/jenkins/share/JobShareAction/index.jelly` and `core/src/main/resources/jenkins/share/ShareManagementLink/index.jelly`.

## Phase 5 — US3 Download a firmware image (P2)

**Goal** — Preserve filenames and resume large downloads while charging only completed transfers.

**Independent test** — With cap one, request the tail, interrupt and resume, compare the reconstructed file digest, and race another transfer. Confirm one completed charge, the exact 409 exhaustion message on list and new downloads, and continued Summary access.

- [ ] T019 [P] [US3] Implement durable reservation and interval accounting in `core/src/main/java/jenkins/share/ShareTransferStore.java`. Implement `data-model.md` fields `Transfer.transfer ID`, `Transfer.share`, `Transfer.artifact path/version/size`, `Transfer.covered byte intervals`, `Transfer.reservation`, `Transfer.last activity` and `Transfer.completion state` plus `Share.cap` and `Share.view/download counters`. Commit charges atomically with coverage, release idle slots and emit FINE completion events.
- [ ] T020 [P] [US3] Implement ArtifactManager-backed listing and bounded range streaming in `core/src/main/java/jenkins/share/SharedArtifactReader.java`. Follow the contract for immutable file identity, original filename, stable metadata, HEAD and 200/206/416 handling. Report successfully written intervals without holding store locks across writes.
- [ ] T021 [US3] After T013 and T019–T020, expose artifact listing, guarded allocation POST and transfer URLs in `core/src/main/java/jenkins/share/SharedArtifactsAction.java`, `core/src/main/java/jenkins/share/SharedBuildPage.java` and `core/src/main/resources/jenkins/share/SharedArtifactsAction/index.jelly`. Apply the contract's scoped form token, narrowly scoped crumb handling and exhaustion behavior.

## Phase 6 — US4 Follow pipeline evidence (P2)

**Goal** — Follow eligible upstream and downstream runs, including newly completed related builds.

**Independent test** — Share Related builds, complete a downstream after issuance and reload. Follow its scoped page and check direct requests after creator departure, policy change or deletion, including a cyclic graph.

- [ ] T022 [P] [US4] Implement startup rebuilding and live lifecycle updates of `data-model.md` field `Related edge and approval.directed upstream/downstream build keys` from recorded causes in `core/src/main/java/jenkins/share/RelatedBuildIndex.java`. Reuse stable job identities and lifecycle notifications from T004.
- [ ] T023 [US4] After T022, implement traversal and durable approval in `core/src/main/java/jenkins/share/RelatedBuildService.java`. Implement `data-model.md` field `Related edge and approval.approval` keyed by share and related build with time and creator identity. Enforce reachability and current inherited policy on every request, verify creator Job/Read on first inclusion and prune deleted entries.
- [ ] T024 [US4] After T021 and T023, implement listing and direct related routes in `core/src/main/java/jenkins/share/SharedRelatedAction.java`, `core/src/main/java/jenkins/share/SharedBuildPage.java` and `core/src/main/resources/jenkins/share/SharedRelatedAction/index.jelly`. Use exact reversible job-name encoding and project Summary, selected Console/Tests and eligible relationships. Omit Artifacts and Run again on related pages.

## Phase 7 — US5 Retry a test build (P2)

**Goal** — Queue an eligible rerun with approved changes and expose holder-specific progress.

**Independent test** — Change one allowed choice and verify queue authorization, preserved protected parameters, cause and holder-scoped number/result. Try an invalid choice, a disabled job and a second holder page.

- [ ] T025 [P] [US5] Implement current opt-in, buildability and safe parameter replay in `core/src/main/java/jenkins/share/SharedRerunParameters.java` and `core/src/main/resources/jenkins/share/ShareJobProperty/config.jelly`. Apply `data-model.md` field `Sharing policy.approved rerun parameters` and expose only approved editable string and choice fields.
- [ ] T026 [P] [US5] Implement normal Jenkins queue authorization, submission-specific anti-coalescing, attributed cause and queue/run correlation in `core/src/main/java/jenkins/share/SharedRerunService.java` and `core/src/main/java/jenkins/share/SharedRerunCause.java`. Implement `data-model.md` fields `Rerun.share ID`, `Rerun.short-lived holder handle`, `Rerun.queue ID`, `Rerun.resulting build key` and `Rerun.cause` (label, sharer snapshot and non-secret reference).
- [ ] T027 [US5] After T024–T026, add action-bound one-time form tokens, scoped crumb handling, submission and isolated status in `core/src/main/java/jenkins/share/SharedRerunAction.java`, `core/src/main/java/jenkins/share/SharedBuildPage.java`, `core/src/main/resources/jenkins/share/SharedRerunAction/index.jelly` and `src/main/js/pages/shared-build.js`. Apply the contract's parameter and buildability statuses, page-local handle, idle expiry and best-effort leave invalidation.

## Phase 8 — US6 Deliver a link from Jenkins (P3)

**Goal** — Test and deliver links using Mailer or approved chat destinations, with durable deferred sending and retries.

**Independent test** — Test all providers, including safe diagnostics on failure and rejection of unapproved redirects. Defer Teams delivery until completion or abort, restart during retry and confirm invalidated links are cancelled before dispatch. Verify failures preserve the copyable link.

- [ ] T028 [P] [US6] Implement optional Mailer integration in `core/src/main/java/jenkins/share/ShareMailDelivery.java` and Slack, Teams, Mattermost and Google Chat card delivery in `core/src/main/java/jenkins/share/ShareChatDelivery.java`. Resolve approved destination IDs server-side, use controller proxy settings, enforce the 30-second deadline and recheck redirects. Return status and sanitized diagnostics for test sends.
- [ ] T029 [P] [US6] Implement durable dispatch state and per-user recency in `core/src/main/java/jenkins/share/ShareDeliveryStore.java`. Implement `data-model.md` fields `Delivery and recent destinations.share ID`, `Delivery and recent destinations.provider`, `Delivery and recent destinations.approved destination ID or email recipients`, `Delivery and recent destinations.timing`, `Delivery and recent destinations.attempts`, `Delivery and recent destinations.due time`, `Delivery and recent destinations.sanitized result` and `Delivery and recent destinations.per-user recency list`. Encrypt pending URL credentials and remove them when work ends.
- [ ] T030 [US6] After T028–T029, implement finalized-run dispatch, 1/5/15 minute retries, restart reconciliation and atomic attempt claiming in `core/src/main/java/jenkins/share/ShareDeliveryWorker.java`. Recheck link and destination on every attempt, cancel obsolete work and record sanitized outcomes through T007.
- [ ] T031 [US6] After T017 and T030, add recipients, recent safe destination names, test sends and deferred delivery options to `core/src/main/java/jenkins/share/BuildShareAction.java` and `core/src/main/resources/jenkins/share/BuildShareAction/index.jelly`. Report status and failures on the build list and keep creation successful independently of delivery.

## Phase 9 — Polish and cross-cutting concerns

- [ ] T032 [P] Localize the complete holder surface through Jenkins message bundles in `core/src/main/resources/jenkins/share/Messages.properties`, `Messages_fr.properties`, `Messages_de.properties`, `Messages_ja.properties`, `Messages_ko.properties`, `Messages_pt_BR.properties`, `Messages_zh_CN.properties` and `Messages_es.properties` in that same directory. Wire holder route and view strings to the bundles and verify all eight locales.
- [ ] T033 [P] Implement opt-in weekly reporting in `core/src/main/java/jenkins/share/ShareTelemetry.java` for the `data-model.md` `Audit event.weekly opt-in aggregate`. Report creations, sections, delivery types and fraction opened without credentials or destinations.
- [ ] T034 Run the reactor suite and the acceptance scenarios in `specs/001-shared-build-links/quickstart.md`, including separate 1–3 GB range and 40-client p95 runs. Record outcomes there and capture SC-006 onboarding and SC-001/002 post-LTS cohort measures on their respective rollout schedules.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → US4 → US5 → US6 → Polish is the suggested delivery order. Once the foundation is ready, US2 can start service and settings work alongside US1. US3–US5 can start backing components independently, then integrate after the common US1 page lands. Sequence changes to that page as US3 → US4 → US5. US6 can start its provider and store work after the foundation and integrates with the US2 build list. Each checkpoint uses the common foundation and an appropriate link fixture. Other optional sections need not be exercised.

### Parallel execution examples

| Story | Independent work |
| --- | --- |
| US1 | Run T008 creation, T009 routing and T010 content projection together. |
| US2 | Run T015 lifecycle management and T016 settings views together. |
| US3 | Run T019 transfer accounting and T020 artifact streaming together. |
| US4 | Run T022 cause indexing alongside US3 transfer work before wiring the common page. |
| US5 | Run T025 parameter validation and T026 queue correlation together after the US2 settings views land. |
| US6 | Run T028 provider delivery and T029 durable storage together. |

## Implementation strategy

Deliver Setup, Foundation and US1 as the MVP. Validate signed-out access and isolation between separately scoped links before adding governance. Add each remaining story at its checkpoint and run the full quickstart after integration.
