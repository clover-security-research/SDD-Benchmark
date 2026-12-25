---
description: "Implementation tasks for Shared Build Links"
---

# Tasks: Shared Build Links

Use [the specification](spec.md) for acceptance criteria, [the plan](plan.md) and [research](research.md) for integration choices, [the contract](contracts/shared-links.md) for routes and responses, and [the model](data-model.md) for persistence and transition rules. Paths are repository-relative. A [P] task can run alongside the work identified below once its prerequisites are complete.

## Phase 1 — Setup

- [X] T001 Prepare the shared JenkinsRule fixture in `test/src/test/java/jenkins/share/SharedBuildLinksFixture.java` using the existing dependencies in `test/pom.xml`. Provide two folders, scoped users, disabled anonymous read, a parameterized job and controllable time per quickstart.md.

## Phase 2 — Foundation

- [X] T002 [P] Implement stable identity assignment and lookup in `core/src/main/java/jenkins/share/BuildIdentity.java` per data-model.md (`Build identity.Stable job UUID`, `Build identity.run UUID`, `Build identity.current full job name`, `Build identity.build number`). Resolve a retained Run across renames and moves.
- [X] T003 [P] Declare Run/Share in `core/src/main/java/hudson/model/Run.java` and implement the authenticated job ACL check, preview gate, inherited scope and time-dependent caps in `core/src/main/java/jenkins/share/SharePolicy.java` per data-model.md (`Policy.Controller availability`, `Policy.explicit read implication`, `Policy.maximum days`, `Policy.individual optional section flags`, `Policy.disabled item UUIDs`). Serialize cap changes and extensions.
- [X] T004 Implement atomic per-link XmlFile persistence and indexes in `core/src/main/java/jenkins/share/ShareLinkStore.java` per data-model.md (`Link.Non-redeemable management UUID`, `Link.digest`, `Link.encrypted bearer`, `Link.owning build`, `Link.trimmed nonblank label`, `Link.immutable creator ID`, `Link.display snapshot`, `Link.createdAt`, `Link.expiresAt`, `Link.selected sections`, `Link.allowance`, `Link.revocation actor/time`, `Link.views`, `Link.firstViewAt`, `Link.completed downloads`, `Link.destinations`). Use SecureRandom and Secret, publish after persistence, reconcile on startup and collect records, pending work and indexes on deletion.
- [X] T005 Implement current-grant resolution and authenticated creation validation in `core/src/main/java/jenkins/share/ShareLinkService.java`. Apply controller-zone date conversion, build and section eligibility, limits and destination checks across channels. Register section handlers incrementally and reject unavailable sections. Evaluate policy and grant state before conditional responses, ranges or actions. Distinguish 404 and 410 per contract.

## Phase 3 — US1 Show a customer a build (P1, MVP)

**Independent test.** With anonymous read disabled, alternate a Summary link and a Console link in one signed-out browser. Compare HTML and JSON, then remove the creator and open both again.

- [X] T006 [P] [US1] Cover dialog, CLI and REST creation, context paths, both origins, per-link scope and creator removal in `test/src/test/java/jenkins/share/SharedBuildLinksSummaryTest.java` before wiring the routes.
- [X] T007 [P] [US1] Implement create-share-link arguments, caller-scoped lookup, diagnostics and URL output in `core/src/main/java/hudson/cli/CreateShareLinkCommand.java` using the creation service.
- [X] T008 [US1] Expose sidebar and overflow Share, the authenticated create POST and copy dialog in `core/src/main/java/jenkins/share/BuildShareAction.java` and `core/src/main/resources/jenkins/share/BuildShareAction/dialog.jelly`. Provide contract defaults, explanations and eligible controls, preserve ordinary crumb checks, and return the configured resource/controller URL with its context path.
- [X] T009 [US1] Add explicit holder route and verb dispatch in `core/src/main/java/jenkins/share/ShareRootAction.java` and narrow resource-origin access in `core/src/main/java/jenkins/security/ResourceDomainFilter.java`. Support signed-out access, local assets, restrictive CSP, no-store and no-referrer.
- [X] T010 [P] [US1] Render the scoped Summary projection as HTML and JSON in `core/src/main/java/jenkins/share/SharedSummary.java` and `core/src/main/resources/jenkins/share/SharedSummary/index.jelly`. Show the contracted fields and safe causes under the label and standard header, omit ordinary navigation, and record successful summary views and first open atomically.
- [X] T011 [P] [US1] Implement annotated masked console, sanitized links, plain-text attachment and offset reads in `core/src/main/java/jenkins/share/SharedConsole.java`. Package five-second refresh until completion in `src/main/js/pages/shared-console.js` and wire the console routes and scoped continuation links through T009.

## Phase 4 — US2 Control external access (P1)

**Independent test.** Use sibling folders to distinguish local and global suspension. Extend and duplicate a link, revoke one copy, and verify the next request and post-restart state of each link.

- [X] T012 [P] [US2] Cover the management permission matrix, changing lifetime caps, retained-build expiry, selective restoration, move/restart/delete and independent copies in `test/src/test/java/jenkins/share/SharedBuildLinksManagementTest.java`.
- [X] T013 [P] [US2] Implement the Run/Share build list, creator-only copy, extension and revocation, and fresh Share again flow in `core/src/main/java/jenkins/share/BuildShareAction.java` and `core/src/main/resources/jenkins/share/BuildShareAction/links.jelly`. Display all contracted usage and delivery columns.
- [X] T014 [P] [US2] Connect Job/Configure job and folder settings and the job Shared links tab to policy and reference-based revocation in `core/src/main/java/jenkins/share/ItemShareAction.java` and `core/src/main/resources/jenkins/share/ItemShareAction/index.jelly`.
- [X] T015 [P] [US2] Expose read implication in Configure Global Security and administrator settings, filters and bulk revocation under Manage Jenkins in `core/src/main/java/jenkins/share/ShareSecurityConfiguration.java`, `core/src/main/java/jenkins/share/ShareManagementLink.java` and `core/src/main/resources/jenkins/share/ShareManagementLink/index.jelly`. Recheck permissions on each management POST.

## Phase 5 — US3 Deliver a firmware image (P2)

**Independent test.** Interrupt and resume a 1–3 GB image, compare bytes and filename, then race two downloads for the final slot. Confirm exhaustion leaves Summary accessible.

- [X] T016 [P] [US3] Cover Range, HEAD, restart, interrupted coverage, concurrent last-slot use and exhaustion in `test/src/test/java/jenkins/share/SharedBuildLinksArtifactTest.java`, including unlimited and empty-file completion.
- [X] T017 [P] [US3] Implement the durable coverage ledger in `core/src/main/java/jenkins/share/TransferLedger.java` per data-model.md (`Transfer.Opaque attempt ID`, `Transfer.link`, `Transfer.file path`, `Transfer.size`, `Transfer.version`, `Transfer.reservation`, `Transfer.lease deadline`, `Transfer.merged delivered byte intervals`, `Transfer.terminal flag`). Follow its lease fencing, crash recovery and atomic settlement rules.
- [X] T018 [US3] Register artifact eligibility, listing and streamed VirtualFile attachments in `core/src/main/java/jenkins/share/SharedArtifacts.java`. Confine paths and symlinks to the original archive, preserve filenames, validate ranges, and use the ledger with the contract’s continuation redirect, 409, 410 message and 416 responses.

## Phase 6 — US4 Retry a failed device test (P2)

**Independent test.** Open a failed case, compare the masked log, change a device choice and follow the queue item into its build. Disable the job before a second submission and verify refusal.

- [X] T019 [P] [US4] Cover case access, unavailable JUnit, parameter handling, queue authorization, refusal and operation isolation in `test/src/test/java/jenkins/share/SharedBuildLinksRerunTest.java`.
- [X] T020 [P] [US4] Register Tests eligibility and scoped summary/case projections in `core/src/main/java/jenkins/share/SharedTests.java` with a typed extension and version-checked installed-plugin bridge. Resolve case keys within the current run and handle missing or incompatible JUnit.
- [X] T021 [P] [US4] Implement explicit rerun submission and progress lookup in `core/src/main/java/jenkins/share/SharedRerun.java` and cause rendering in `core/src/main/java/jenkins/share/ShareLinkCause.java` per data-model.md (`Rerun.Operation handle`, `Rerun.link reference`, `Rerun.queue ID`, `Rerun.assigned run identity`, `Rerun.last status`). Restrict crumb exemption to the contracted POST, check Origin, eligibility and current parameter definitions, preserve protected values server-side, schedule with ordinary queue authorization and use the exact escaped cause text.
- [X] T022 [US4] Connect original-build rerun controls and polling to the scoped operation in `core/src/main/resources/jenkins/share/SharedRerun/index.jelly` and `src/main/js/pages/shared-rerun.js`. Display conflict or queued state, then the assigned number and current result.

## Phase 7 — US5 Trace release evidence (P2)

**Independent test.** Complete a downstream deployment after sharing, open it by job and number, then navigate to eligible upstream evidence. Check cycles, unrelated addresses and disabled branches.

- [X] T023 [P] [US5] Exercise later arrivals, cycles, deduplication, blocked intermediate jobs, rename/name reuse and related subroute scope in `test/src/test/java/jenkins/share/SharedBuildLinksRelatedTest.java`.
- [X] T024 [P] [US5] Maintain and reconcile the reverse cause index in `core/src/main/java/jenkins/share/ShareCauseIndex.java` per data-model.md (`Cause edge.Upstream run identity`, `Cause edge.downstream run identity`). Observe running and newly assigned builds, rebuild from retained causes after startup and prune deleted endpoints.
- [X] T025 [US5] Register Related eligibility, HTML/JSON navigation and subroutes in `core/src/main/java/jenkins/share/SharedRelatedBuilds.java`. Resolve permitted reachability from the original on each request, encode each full-name segment, and project recursive upstreams and immediate downstreams of the displayed run with a visited set. Reuse Summary and eligible Console/Tests only.

## Phase 8 — US6 Notify a customer team (P3)

**Independent test.** Display an exact inert provider rejection, then defer a Teams card to completion. Exercise abort, retries, restart, suppression and recent-URL isolation.

- [X] T026 [P] [US6] Exercise the notification journey, Mailer availability, provider responses, redirects, proxy, deadline and restart between retries in `test/src/test/java/jenkins/share/SharedBuildLinksDeliveryTest.java` using controlled transports and time.
- [X] T027 [P] [US6] Implement Slack, Teams, Mattermost and Google Chat card transports and authenticated sample sends in `core/src/main/java/jenkins/share/ShareWebhook.java`. Apply the research and plan’s outbound rules at every hop, honor configured proxy routing and enforce the total deadline. Return status/body separately from transport failures.
- [X] T028 [P] [US6] Implement typed email delivery and the version-checked Mailer bridge in `core/src/main/java/jenkins/share/ShareEmail.java` using configured SMTP and validated recipients.
- [X] T029 [US6] Implement immediate and completion-triggered sends in `core/src/main/java/jenkins/share/ShareDeliveryWorker.java` per data-model.md (`Delivery.Destination type`, `Delivery.encrypted target`, `Delivery.sample/deferred mode`, `Delivery.status`, `Delivery.due time`, `Delivery.retry ordinal`, `Delivery.attempt claim`, `Delivery.sanitized outcome`). Recover claims, recheck grant usability, apply the retry schedule and publish terminal failure in the build list.
- [X] T030 [US6] Integrate delivery choices across dialog, REST and CLI via `core/src/main/java/jenkins/share/ShareLinkService.java` and `core/src/main/resources/jenkins/share/BuildShareAction/dialog.jelly`. Store suggestions per data-model.md (`Delivery.Recent distinct chat URLs`) and render exact sample status/body as inert text.

## Phase 9 — Polish and cross-cutting validation

- [X] T031 [P] Implement lifecycle and delivery audit events, count logging and weekly opt-in telemetry in `core/src/main/java/jenkins/share/ShareAudit.java` and `core/src/main/java/jenkins/share/ShareTelemetry.java` per data-model.md (`Aggregate.Weekly creation bucket`, `Aggregate.section/delivery counts`, `Aggregate.first-open numerator`). Wire durable transitions to audit extensions with the specified levels, fields and redactions.
- [X] T032 [P] Localize holder pages, errors and controls in `core/src/main/resources/jenkins/share/Messages.properties` and sibling fr, de, es, it, ja, ko and pt_BR bundles. Verify keyboard operation and fallback.
- [X] T033 [P] Implement the one-time installation/upgrade enablement decision in `core/src/main/java/jenkins/share/ShareLinks.java`. Preserve explicit choices and apply the preview gate and partner, weekly and LTS milestones in plan.md. Verify compatibility on the target release lines before shipment.
- [X] T034 [P] Implement the ten-minute, 40-recipient workload in `test/src/test/java/jenkins/share/SharedBuildLinksLoadTest.java`. Sample in-flight and retained page storage each second, assert p99 below 64 MB, change policy and relations mid-run, and repeat freshness checks on a running build.
- [ ] T035 Run the reactor and signed-out trials in `specs/001-shared-build-links/quickstart.md`. Check all six journeys, both origins, ordinary CSRF, eight locales, load results and suite discovery. Verify consenting partner cohort measurement for SC-001–003 against the post-LTS windows and thresholds in spec.md.

T035 remains open for the consenting partner cohort measurements. The planned May 2027 LTS and its observation windows are in the future. Local validation results are recorded in [quickstart.md](quickstart.md#implementation-validation).

## Dependencies and parallel execution

Setup → foundation (T002 and T003 together, then T004 and T005) → US1. US2, US3, US4 and US6 build on US1 independently. US5 can build its index after US1 and needs US4’s Tests projection to complete its evidence journey. Integrate shared route registrations and dialog edits sequentially. Finish with Phase 9 and run T035 last.

| Story | Parallel example |
| --- | --- |
| US1 | T006 and T007 can start together. After dispatch exists, develop T010 and T011 in separate projection files, then register both. |
| US2 | T012–T015 cover distinct fixtures and management surfaces. |
| US3 | T016 and T017 can proceed together before T018. |
| US4 | T019–T021 use separate files. Wire the progress UI after T021. |
| US5 | T023 and T024 can proceed together before integrating related routes. |
| US6 | T026–T028 use independent fixtures and transports. Integrate the worker and creation controls afterward. |

## Implementation strategy

Deliver phases 1–3 as the MVP and demonstrate the signed-out Summary and Console isolation check. Add management before the partner trials, then validate firmware, QA, provenance and notification increments against their independent checks. Run the combined acceptance and workload gates before enabling the feature for release cohorts.
