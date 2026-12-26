# Tasks: Inbound Webhook Triggers

**Input** [Plan](plan.md), [specification](spec.md), [model](data-model.md), [interfaces](contracts/webhooks.md), [research](research.md) and [validation](quickstart.md).

Paths start at repository root. [P] marks independent work within a ready group. Field references use descriptive entity names for the prose model. Each citation applies to every field in its list.

## Phase 1: Setup

- [X] T001 Verify Java 21, Maven 3.9.6+ and the baseline quick build from specs/001-inbound-webhook-triggers/quickstart.md against pom.xml without adding runtime dependencies.
- [X] T002 Prepare disposable provider requests, exact form bytes and expected outcomes for FR-07 in test/src/test/resources/jenkins/webhooks/providers.json.

## Phase 2: Foundational prerequisites

- [X] T003 [P] Implement activation checks and persisted defaults per data-model.md (GlobalSettings.workerCount, GlobalSettings.historyLimit, GlobalSettings.timeoutSeconds, GlobalSettings.approvedHttpsOrigins) in core/src/main/java/jenkins/webhooks/WebhookConfiguration.java.
- [X] T004 [P] Define immutable revisions and JobProperty persistence in core/src/main/java/jenkins/webhooks/WebhookProperty.java per data-model.md (Job.hooks, Hook.uuid, Hook.name, Hook.preset, Hook.secret, Hook.version, Hook.enabled, Hook.ownerUserId, Hook.selectedEvents, Hook.glob, Hook.mappings, Mapping.parameter, Mapping.path, Hook.additionalJobNames, Hook.callback, Hook.audit, Audit.actorId, Audit.utcInstant, Audit.operation, Audit.changedFieldNames).
- [X] T005 [P] Model transitions in core/src/main/java/jenkins/webhooks/Attempt.java per data-model.md (Attempt.uuid, Attempt.sequence, Attempt.hookUuid, Attempt.hookVersion, Attempt.deliveryId, Attempt.receiptUtc, Attempt.remoteAddress, Attempt.authenticated, Attempt.state, Attempt.reasons, Attempt.event, Attempt.ref, Attempt.filterExpectations, Attempt.mappingResults, Attempt.originalAttemptUuid, Attempt.replayActor, Attempt.duplicateOf, Attempt.targets, Attempt.callback).
- [X] T006 Implement controller-key authenticated storage and ID binding in core/src/main/java/jenkins/webhooks/ProtectedEnvelope.java per data-model.md (Envelope.headers, Envelope.query, Envelope.rawBody, Envelope.nonce, Envelope.ciphertext, Envelope.effectiveValues, Envelope.callbackDetails).
- [X] T007 Implement single-writer grouped commits, checksums, recovery, disk checks, retention, active pins and atomic snapshot compaction under JENKINS_HOME/webhooks in core/src/main/java/jenkins/webhooks/AttemptJournal.java per data-model.md (Journal.recordLength, Journal.version, Journal.sequence).

**Checkpoint** Configuration and journal primitives can load before accepting requests.

## Phase 3: User Story 1 – Build once for a matching event (P1, MVP)

**Goal** Authenticate, persist and dispatch a matching primary build under live authority.
**Independent test** Send signed main and off-branch pushes, race retries across restart and rotate the secret. Expect one build with branch and SHA, separate duplicate and filtered records and 403 for stale proof.

### Acceptance tests

- [X] T008 [P] [US1] Cover all presets, raw forms, chunking, ambiguous proofs, status matrix, rotation races and crumb scope from contracts/webhooks.md in test/src/test/java/jenkins/webhooks/WebhookInboundTest.java.
- [X] T009 [P] [US1] Exercise crash boundaries, corruption, concurrent claims, eviction, disabled receipts, overload and disk failure in core/src/test/java/jenkins/webhooks/WebhookJournalTest.java.
- [X] T010 [P] [US1] Cover property limits, one-time display, edit authority, owner removal, takeover, queue identity, restart reconciliation and ordinary builds in test/src/test/java/jenkins/webhooks/WebhookBuildTest.java.

### Implementation

- [X] T011 [P] [US1] Compile event selections, full globs, restricted paths and preset defaults per contracts/webhooks.md in core/src/main/java/jenkins/webhooks/WebhookRules.java. Evaluate strict JSON and record filter and mapping diagnostics with safe UTF-8 truncation.
- [X] T012 [P] [US1] Implement raw proof checks, provider extraction after authentication and generated IDs per FR-07–08 in core/src/main/java/jenkins/webhooks/WebhookPreset.java.
- [X] T013 [US1] Implement locked validation, actor checks, owner preservation, takeover, audit, secret generation/replacement and revision invalidation in core/src/main/java/jenkins/webhooks/HookService.java. Check editor Build on affected inputs and targets.
- [X] T014 [US1] Guard staged imports, copy and property replacement before live mutation in core/src/main/java/hudson/model/AbstractItem.java, core/src/main/java/hudson/model/Items.java and core/src/main/java/hudson/model/Job.java. Preserve trusted reloads and unrelated edits, reject forged metadata and regenerate copy credentials.
- [X] T015 [US1] Publish UUID lookup after successful save and maintain it through load, move and deletion in core/src/main/java/jenkins/webhooks/HookIndex.java.
- [X] T016 [US1] Register every Job via TransientActionFactory in core/src/main/java/jenkins/webhooks/WebhooksAction.java with read checks, normal CSRF-protected Configure POST operations and no-store one-time secret responses.
- [X] T017 [US1] Render owner-first CRUD, audit, URL, preset controls, GitLab token entry and rotation in core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly with core/src/main/resources/jenkins/webhooks/Messages.properties.
- [X] T018 [US1] Atomically recheck revision, reserve capacity, claim IDs and commit receipt decisions before acknowledgment in core/src/main/java/jenkins/webhooks/Admission.java. Keep rejected metadata separate and retain claims across retries and recovery.
- [X] T019 [US1] Implement exact POST exclusion in core/src/main/java/jenkins/webhooks/WebhookCrumbExclusion.java and bounded UnprotectedRootAction ingress in core/src/main/java/jenkins/webhooks/WebhookEndpoint.java including strict decoding, media checks and all contract responses.
- [X] T020 [US1] Persist target lifecycle in core/src/main/java/jenkins/webhooks/Target.java per data-model.md (Target.attemptUuid, Target.fullName, Target.owner, Target.replayActor, Target.effectiveParameters, Target.queueId, Target.runExternalId, Target.number, Target.url, Target.timestamps, Target.result, Target.reason, Target.state).
- [X] T021 [US1] Bind declared inputs with defaults, createValue and isValid in core/src/main/java/jenkins/webhooks/ParameterBinder.java. Reserve callback_url and fail unsupported conversions locally.
- [X] T022 [US1] Separate distinct and ordinary queue work with a persistent QueueAction in core/src/main/java/jenkins/webhooks/WebhookMarker.java and expose hook, delivery and source via core/src/main/java/jenkins/webhooks/WebhookCause.java.
- [X] T023 [US1] Resolve live owner and optional actor, enforce Build Now eligibility under ACL.as2 and provide marked queue authentication in core/src/main/java/jenkins/webhooks/WebhookAuthority.java. Recheck actual identity, hook and rights outside the lock in core/src/main/java/hudson/model/Executor.java before start.
- [X] T024 [US1] Persist intent before scheduleBuild2 with normal quiet period, parameters, cause and marker in core/src/main/java/jenkins/webhooks/Dispatcher.java. Stop stale or unauthorized work and record failures.
- [X] T025 [US1] Publish queue exits and run changes to core/src/main/java/jenkins/webhooks/Reconciler.java through listeners. Match markers after reload, resume only unsubmitted work and settle uncertain submissions, cancellations and deleted runs off the queue lock.
- [X] T026 [US1] Start bounded FIFO workers after job and queue load in core/src/main/java/jenkins/webhooks/WebhookWorkers.java. Process pinned revisions once, gate ingress and execution on activation, reconcile on resume and drain writes at shutdown.

## Phase 4: User Story 2 – Route one request to several jobs (P1)

**Goal** Fan out safely while preserving owner and job-specific inputs.
**Independent test** Add three jobs as a teammate, override ENV twice and revoke one target’s Build. Verify distinct values, owner execution and isolated skips.

- [X] T027 [P] [US2] Cover mixed defaults, invalid values, empty and false overrides, repeated keys and reserved names in core/src/test/java/jenkins/webhooks/WebhookParametersTest.java.
- [X] T028 [P] [US2] Cover primary loss, missing targets, permission changes before dispatch and start, credentials and downstream access in test/src/test/java/jenkins/webhooks/WebhookRoutingTest.java.
- [X] T029 [P] [US2] Add query precedence and repeated-key rejection before admission in core/src/main/java/jenkins/webhooks/WebhookEndpoint.java and per-job conversion in core/src/main/java/jenkins/webhooks/ParameterBinder.java.
- [X] T030 [P] [US2] Add full-name target editing in core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly and enforce affected-job authority and immutable target snapshots in core/src/main/java/jenkins/webhooks/HookService.java.
- [X] T031 [US2] Expand core/src/main/java/jenkins/webhooks/Dispatcher.java to resolve distinct targets once, gate on primary authority, schedule independently and seal outcomes with partial reasons or total failure.

## Phase 5: User Story 3 – Diagnose and retry a delivery (P2)

**Goal** Explain decisions and safely replay retained requests.
**Independent test** Compare reader UI and depth-one JSON for a filtered request. Deny reader replay and let a builder retry under changed rules with a linked ID and unchanged original.

- [X] T032 [P] [US3] Verify list and expanded API fields, ordering, hidden targets, encoded secrets and inert rendering in test/src/test/java/jenkins/webhooks/WebhookHistoryTest.java.
- [X] T033 [P] [US3] Verify POST status codes, parallel suffix allocation, unavailable inputs and dual authority through queue start in test/src/test/java/jenkins/webhooks/WebhookReplayTest.java.
- [X] T034 [P] [US3] Build request-scoped sanitized DTOs for both JSON routes in core/src/main/java/jenkins/webhooks/HistoryView.java per contracts/webhooks.md. Mask across all fields and omit unsafe content and invisible target details.
- [X] T035 [P] [US3] Implement current-rule replay without sender reauthentication in core/src/main/java/jenkins/webhooks/Admission.java with atomic collision-free suffixes, original linkage and current actor plus owner checks for each target.
- [X] T036 [US3] Wire nested Api exports and protected replay POST with 202/403/409 responses in core/src/main/java/jenkins/webhooks/WebhooksAction.java and core/src/main/java/jenkins/webhooks/DeliveriesAction.java.
- [X] T037 [US3] Link history from core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly and render escaped expandable diagnostics, visible results and explained replay controls in core/src/main/resources/jenkins/webhooks/DeliveriesAction/index.jelly.

## Phase 6: User Story 4 – Receive a combined result (P2)

**Goal** Notify an approved destination after all targets settle.
**Independent test** Stagger success and failure, cancel a queued target and return 503 then 200. Verify identical failure summaries, no early send and final response in history.

- [X] T038 [P] [US4] Exercise combined JSON, suppression, lost runs, restart and retry exhaustion in test/src/test/java/jenkins/webhooks/WebhookCallbackTest.java.
- [X] T039 [P] [US4] Verify precedence, proxy use, resolution restrictions, redirect limits and deadline handling in core/src/test/java/jenkins/webhooks/WebhookDestinationTest.java.
- [X] T040 [P] [US4] Persist callback transitions in core/src/main/java/jenkins/webhooks/Callback.java per data-model.md (Callback.destination, Callback.source, Callback.jsonBytes, Callback.tryCount, Callback.nextDeadline, Callback.status, Callback.error, Callback.elapsedTime, Callback.responsePreview, Callback.state).
- [X] T041 [P] [US4] Implement query → mapping → setting selection and approved HTTPS origin, resolution and egress checks without fallback in core/src/main/java/jenkins/webhooks/DestinationPolicy.java.
- [X] T042 [US4] Add callback setting to core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly and persist selection at dispatch in core/src/main/java/jenkins/webhooks/Dispatcher.java. In core/src/main/java/jenkins/webhooks/Reconciler.java wait for sealed terminal targets, suppress zero starts and freeze contract JSON using Result.combine.
- [X] T043 [US4] Implement isolated bounded sends in core/src/main/java/jenkins/webhooks/CallbackSender.java via ProxyConfiguration.newHttpClientBuilder, approved manual redirects and one deadline per try. Gate on activation, omit credentials and persist research.md retry delays and interrupted-send recovery.
- [X] T044 [US4] Expose masked status, timing, error and bounded preview through core/src/main/java/jenkins/webhooks/HistoryView.java and core/src/main/resources/jenkins/webhooks/DeliveriesAction/index.jelly.

## Phase 7: User Story 5 – Migrate and operate hooks (P3)

**Goal** Preserve legacy callers and support consistent administration and automation.
**Independent test** Convert a token job, exercise both routes, round-trip configuration, reduce retention and restart. Compare CLI, UI and JSON and verify suspension preserves data.

- [X] T045 [P] [US5] Exercise all four commands with CLICommandInvoker including ambiguous selections, permissions and stderr exits in test/src/test/java/jenkins/webhooks/WebhookCliTest.java.
- [X] T046 [P] [US5] Cover legacy XML, conversion, forged updates, update-job, form saves, retention, admin restrictions and activation cycles in test/src/test/java/jenkins/webhooks/WebhookOperationsTest.java using test/src/test/resources/jenkins/webhooks/legacy.xml.
- [X] T047 [P] [US5] Implement list and create commands with shared checks, preset defaults and one-time output in core/src/main/java/hudson/cli/ListWebhooksCommand.java and core/src/main/java/hudson/cli/CreateWebhookCommand.java.
- [X] T048 [P] [US5] Implement delete and replay with hook and attempt disambiguation in core/src/main/java/hudson/cli/DeleteWebhookCommand.java and core/src/main/java/hudson/cli/RedeliverWebhookCommand.java. Use shared services and standard CLI errors.
- [X] T049 [P] [US5] Implement admin-only global form and validated saves in core/src/main/resources/jenkins/webhooks/WebhookConfiguration/config.jelly and core/src/main/java/jenkins/webhooks/WebhookConfiguration.java. Apply worker, timeout, origin and retention changes.
- [X] T050 [US5] Add conversion POST via core/src/main/java/jenkins/webhooks/WebhooksAction.java and link from core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly. Reuse the protected token without disclosure and preserve legacy behavior through at least 2028 LTS.
- [X] T051 [US5] Gate UI, CLI, settings, workers, starts and sends consistently via core/src/main/java/jenkins/webhooks/WebhookConfiguration.java and reconcile retained work on reactivation.
- [X] T052 [US5] Expose admin-only rolling counts, latency histograms, pending gauge and callback ratio in core/src/main/java/jenkins/webhooks/WebhookMetrics.java with receipt, start and final-send instrumentation and no payload labels.

## Phase 8: Polish & cross-cutting concerns

- [X] T053 [P] Update core/src/main/resources/hudson/model/BuildAuthorizationToken/help.html and core/src/main/resources/jenkins/webhooks/WebhooksAction/help.html with migration, Generic signing curl, compatible Data Center senders, SHA checkout, callback trust and retry guidance. Localize new UI and CLI strings in core/src/main/resources/jenkins/webhooks/Messages.properties and core/src/main/resources/hudson/cli/Messages.properties.
- [ ] T054 [P] Exercise optional DSL, CasC, Pipeline resume identity, credential access and Graph View cause display per specs/001-inbound-webhook-triggers/quickstart.md with plugin maintainers. Record compatibility gaps there.
- [ ] T055 Run quickstart builds and both test modules on JDK 21 and 25, real WAR provider trials, restart and queue-lock checks, ten-minute load and saturation trials. Record SC-01–05 evidence including partner timing and unaided diagnosis in specs/001-inbound-webhook-triggers/quickstart.md.
- [X] T056 Document consent-based launch cohort and ticket baseline collection, six-month support and twelve-month conversion checks per SC-06–07 in specs/001-inbound-webhook-triggers/quickstart.md.

## Dependencies & execution order

Setup → foundation → US1 → US2 → {US3, US4} → US5 → polish. US3 and US4 can start together after routing. Merge history changes after US3 projections land. US5 CLI needs replay and administration integrates callback settings. Within each story run acceptance cases first, then implement in listed order and rerun the independent scenario before advancing.

## Parallel examples

- US1 can run T008 and T009 together in separate test files.
- US2 can run T027 and T028 together in separate test files.
- US3 can run T032 and T033 together in separate test files.
- US4 can run T038 and T039 together in separate test files.
- US5 can run T045 and T046 together in separate test files.

## Implementation strategy

Deliver the primary-job US1 path as the MVP. Add fan-out before enabling multi-job trials. Validate diagnostics and notification separately, then exercise automation and migration before release. Keep shared-file edits sequential.
