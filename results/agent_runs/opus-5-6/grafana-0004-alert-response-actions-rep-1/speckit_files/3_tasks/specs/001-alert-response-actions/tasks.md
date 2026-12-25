# Tasks: Alert Response Actions

**Input**: Design documents from `/specs/001-alert-response-actions/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for new functionality, and [quickstart.md](./quickstart.md#automated-checks) lists tests that must exist. A task that names a `_test.go` or `.test.tsx` file is finished only when that test passes.

**Organization**: Grouped by user story. Within a story, backend (BE) and frontend (FE) tasks are separate because they must ship in separate PRs.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring [P] tasks (different files, no dependency on an incomplete task in the same group)
- **[Story]**: The user story the task belongs to
- "R3" means decision R3 in [research.md](./research.md)
- Field constraints are not repeated here. A citation such as data-model.md `alert_action.name` points to the canonical definition: the table (or `Attachment`, `Input definition`) and its field

## Path shorthand

- `NG/` = `pkg/services/ngalert/`
- `UI/` = `public/app/features/alerting/unified/`
- All other paths are relative to the repository root

## Decisions made while generating tasks

| # | Decision | Reason |
|---|---|---|
| T-D1 | The built-in part of the `alerting-actions` identity is built in Story 2, not Story 6 | Link silences are created by this identity (R16). Story 6 adds admin grants and the authn client |
| T-D2 | Run entries appear on the instance timeline in Story 1 | The Story 1 goal requires it. The plan listed timeline work under Story 2; Story 2 adds acknowledgements and silences |
| T-D3 | Attachment support on every rule write path is in Story 1, although Story 7 verifies it | Plan safety rule: a missed path silently deletes automation |
| T-D4 | Until Story 4 merges, saving an action with approval required is refused. Until Story 6 merges, only type `http` can be saved | Neither can then be configured without being enforced |
| T-D5 | Until Story 3 merges, `runs` in the link annotation is empty and links with `op: run` are refused | No Run button can appear before manual runs are authorized |
| T-D6 | The link endpoints have hand-written RTK Query endpoints | They are registered by hand, outside the generated API, so no generated client exists |
| T-D7 | In `models.AlertRule`, a nil attachment list in an update means "not specified" and a non-nil empty list means "remove all" | Carries the omitted/empty distinction through paths that do not use `AlertRuleWithOptionals`, such as provisioning and Kubernetes |

---

## Phase 1: Setup

**Purpose**: Switches, configuration and permission names

- [ ] T001 Add the `alertingResponseActions` toggle to `pkg/services/featuremgmt/registry.go` as specified in contracts/configuration.md, then run `make gen-feature-toggles`
- [ ] T002 [P] Add `[unified_alerting.response_actions]` from contracts/configuration.md to `conf/defaults.ini` and `conf/sample.ini`; parse it into a `ResponseActions` struct in `pkg/setting/setting_unified_alerting.go`. Invalid values (including bad CIDRs) return an error naming the key. Cover defaults and each invalid key in `pkg/setting/setting_unified_alerting_test.go`
- [ ] T003 [P] Add `ActionAlertingActionsRead`, `ActionAlertingActionsWrite` and `ActionAlertingActionsApprove` (`alert.actions:read|write|approve`) to `pkg/services/accesscontrol/models.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, models, authorization and the service shell used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 Create domain types in `NG/models/response_actions.go`: action, input definition, attachment, episode, run, approval, response event, message reference and org settings, with typed constants for action types, attachment modes, triggers, phases, run states, error codes and event kinds, following data-model.md `alert_action.type`, data-model.md `Attachment.mode`, data-model.md `alert_action_run.trigger_type`, data-model.md `alert_action_run.phase`, data-model.md `alert_action_run.state`, data-model.md `alert_action_run.error_code` and data-model.md `alert_response_event.kind`. Define the `errutil` errors named in contracts/http-api.md
- [ ] T005 Create the eight tables, their unique keys and indexes, and the nullable `response_actions` column on `alert_rule` and `alert_rule_version`, in `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go`; call it at the end of `pkg/services/sqlstore/migrations/migrations.go`. Follow every table in data-model.md and its Conventions section. Add `TestIntegrationResponseActionMigrations` in `pkg/services/sqlstore/migrations/ualert/response_actions_mig_test.go` checking the unique keys on all three databases
- [ ] T006 [P] Implement the instance key (R3) in `NG/models/response_action_instance_key.go`, producing data-model.md `alert_action_episode.instance_key`. Test in `response_action_instance_key_test.go` that label order, a folder move and changed auto-routing labels do not change it, and any user label does
- [ ] T007 [P] Implement the authorization service in `NG/accesscontrol/actions.go`: read, write, approve, "can edit the rule" (`alert.rules:write` and `alert.rules:read` in the folder), run visibility by folder and an SQL folder filter for run lists (R14). Cover each role in `actions_test.go`
- [ ] T008 [P] Declare the three fixed roles and basic-role grants in `NG/accesscontrol/roles.go` as in contracts/configuration.md, including the additions to the combined reader and writer roles; update the snapshots in `NG/accesscontrol/testdata/`
- [ ] T009 [P] Read `contribute/backend/instrumentation.md`, then add the metrics from contracts/configuration.md in `NG/metrics/response_actions.go` and register them once from `NG/metrics/ngalert.go`
- [ ] T010 [P] Implement the atomic rate-limit store (R15) in `NG/store/response_actions_rate.go`, following data-model.md `alert_action_rate.bucket`, data-model.md `alert_action_rate.window_start` and data-model.md `alert_action_rate.hits`. `TestIntegrationResponseActionRate` in `response_actions_rate_test.go` proves parallel callers never exceed the limit
- [ ] T011 [P] Delete an organization's rows from all response-action tables in `pkg/services/org/orgimpl/store.go`, including `runs:<org>` and `links:<org>` rate buckets; extend `pkg/services/org/orgimpl/store_test.go`
- [ ] T012 Create the service shell in `NG/actions/service.go`: the feature gate (toggle and `enabled`, R19), clock, `ngalert.actions` and `ngalert.actions.audit` loggers, an audit helper with the fields in contracts/configuration.md, and `Run(ctx)`. Construct it in `init()` and start it in `Run()` in `NG/ngalert.go`; run `make gen-go` if provider signatures change. The package must not import `NG/api` or `NG/schedule`

**Checkpoint**: The server starts with the toggle on and off, with no behavior change

---

## Phase 3: User Story 1 - Fix a known problem automatically (Priority: P1) 🎯 MVP

**Goal**: An author defines an HTTP action, tests it, attaches it in Automatic mode, and it runs once per instance and episode with a recorded result.

**Independent Test**: Quickstart scenarios 1 and 2: one request per host on three replicas, one run recorded each, none after a restart, and no secret value returned.

### BE: library, rendering and outbound requests

- [ ] T013 [US1] Implement action storage in `NG/store/response_actions.go` (create, get, list, update, delete), scoped by organization, with optimistic locking and the delete guard's row lock. Follow data-model.md `alert_action.org_id`, data-model.md `alert_action.uid`, data-model.md `alert_action.name`, data-model.md `alert_action.description`, data-model.md `alert_action.version` and data-model.md `alert_action.ref_version`. Add `TestIntegrationResponseActionStore` in `response_actions_test.go`
- [ ] T014 [P] [US1] Implement contextual escaping by rewriting the parsed template (R11, every row of its table) in `NG/actions/render/escape.go`. In `escape_test.go`, use hostile values (quotes, slashes, `@`, `..`, CR/LF, template syntax) in every position and check that `if`/`range` branches ending in different positions are rejected
- [ ] T015 [US1] Implement request rendering in `NG/actions/render/render.go` (after T014): template data from FR-003 plus `.RunID`, typed inputs with defaults, warnings for missing labels, JSON body check, 1 MiB output limit, and sample alert data. An empty or invalid destination fails with `render_failed`. Test in `render_test.go`
- [ ] T016 [P] [US1] Implement destination rules in `NG/actions/outbound/address.go`: operator deny, operator allow, built-in deny, otherwise allow, plus allowed-host pattern validation and matching (R10; data-model.md `alert_action.settings.http.allowedHosts`). In `address_test.go` cover IPv4-mapped, NAT64, metadata and unspecified addresses
- [ ] T017 [P] [US1] Implement masking in `NG/actions/outbound/mask.go` (R12): all encodings, prefix-stripped values, always-masked response headers, 4 KiB truncation after masking, and no stored body for secrets under 4 characters. In `mask_test.go` include a secret cut by the 4 KiB limit
- [ ] T018 [US1] Implement the HTTP client in `NG/actions/outbound/client.go` (after T016, T017): proxy and TLS as for webhooks, `Dialer.Control` address check, redirect rules, the `X-Grafana-Action-Run-Id` header, and an outcome that distinguishes "never sent" from "maybe received" with `httptrace` (R4, R10). In `client_test.go` cover DNS rebinding, a redirect to a blocked address, 6 redirects, secure headers dropped on scheme, host or port change, and proxy use
- [ ] T019 [US1] Implement library create, read, update, delete and validation in `NG/actions/library.go` (after T013, T015, T016). Follow the Validation list in data-model.md and data-model.md `alert_action.settings`, data-model.md `alert_action.settings.http.method`, data-model.md `alert_action.settings.http.url`, data-model.md `alert_action.settings.http.headers`, data-model.md `alert_action.settings.http.body`, data-model.md `alert_action.settings.http.contentType`, data-model.md `alert_action.settings.http.acceptedStatusCodes`, data-model.md `alert_action.settings.http.timeoutSeconds`, data-model.md `alert_action.settings.http.tls`, data-model.md `alert_action.inputs`, data-model.md `Input definition.name`, data-model.md `Input definition.type`, data-model.md `Input definition.default` and data-model.md `Input definition.required`. Apply T-D4, and include the check for protected changes against the stored action from the start. Write audit entries. Test in `library_test.go`
- [ ] T020 [US1] Add secret handling to `NG/actions/library_secrets.go` (after T019): encrypt before the transaction, `isSet` on reads, and refuse a destination change without re-entered values. Follow data-model.md `alert_action.secure_settings` and data-model.md `alert_action.secret_version`. Test in `library_secrets_test.go` that no read, error or log contains a planted value

### BE: attachments on every rule write path

- [ ] T021 [US1] Add `ResponseActions` to `AlertRule` in `NG/models/alert_rule.go`, using T-D7. Update `Copy`, `PatchPartialAlertRule`, rule comparison (ignoring data-model.md `Attachment.attachedAt`) and `NG/models/testing.go` generators; extend `alert_rule_test.go`
- [ ] T022 [US1] Persist attachments in `NG/store/rules/{models.go,compat.go,alert_rule.go}` (after T021): versions included, omitted lists kept, data-model.md `Attachment.attachedAt` set and preserved by the server, `ref_version` updated on referenced actions in the same transaction, and the last folder copied to data-model.md `alert_action_run.folder_uid` when a rule is deleted. Extend `alert_rule_test.go`, including a concurrent attach and delete of one action
- [ ] T023 [US1] Implement attachment validation and the `alert.actions:read` check for new or changed attachments in `NG/actions/attachments.go`, following data-model.md `Attachment.actionUid`, data-model.md `Attachment.mode`, data-model.md `Attachment.runOnResolve` and data-model.md `Attachment.inputs`, and the attachment Validation paragraph. Expose it as an interface that the ruler handler, the provisioning service and the legacy rule service accept; T024, T025 and T028 call it before saving. Test in `attachments_test.go`
- [ ] T024 [US1] Support attachments in the ruler API: `NG/api/tooling/definitions/cortex-ruler.go`, `NG/api/validation/api_ruler_validation.go`, `NG/api/api_ruler.go` and `NG/store/rules/deltas.go`. Missing or `null` keeps, `[]` removes. Extend `NG/api/api_ruler_validation_test.go`
- [ ] T025 [US1] Support attachments in the provisioning API (after T024): `NG/api/tooling/definitions/provisioning_alert_rules.go`, `NG/api/compat/compat.go`, `NG/api/api_provisioning.go` (including YAML and JSON export) and `NG/provisioning/alert_rules.go` (create, update, replace group). Extend `NG/provisioning/alert_rules_test.go`
- [ ] T026 [P] [US1] Read `responseActions` on rules in `pkg/services/provisioning/alerting/rules_types.go`, keeping "key absent" distinct from an empty list; extend `rules_types_test.go`
- [ ] T027 [P] [US1] Keep existing attachments when Prometheus-converted groups are re-imported, in `NG/prom/convert.go` and `NG/api/api_convert_prometheus.go`; extend `NG/api/api_convert_prometheus_test.go`
- [ ] T028 [P] [US1] Add `spec.responseActions` to `apps/alerting/rules/kinds/v0alpha1/alertRule_spec.cue` and `apps/alerting/rules/kinds/v1beta1/alertRule_spec.cue`, run `make gen-apps app=alerting/rules`, and convert it in `pkg/registry/apps/alerting/rules/alertrule/compat.go`, `pkg/registry/apps/alerting/rules/conversion.go` and `NG/rules/legacy/service.go`. Test in `pkg/registry/apps/alerting/rules/alertrule/compat_test.go` that `[]` survives conversion between versions despite `omitempty`. Refresh the OpenAPI snapshots in `pkg/tests/apis/openapi_snapshots/`
- [ ] T029 [US1] Add `TestIntegrationResponseActionWritePaths` in `pkg/tests/api/alerting/api_response_actions_attachments_test.go` (after T024, T025, T026, T027, T028): one table covering ruler, provisioning rule and group, file provisioning, Prometheus conversion, both Kubernetes versions, pause, folder-wide update, version restore and contact point rename. An omitted field keeps attachments; `[]` removes them where the path can express it
- [ ] T030 [P] [US1] Leave attachments out of `ruleWithFolder.Fingerprint()` in `NG/schedule/registry.go`, with a comment saying why; assert in `NG/schedule/registry_test.go` that changing them does not reset state

### BE: episodes, execution and API

- [ ] T031 [US1] Implement run storage in `NG/store/response_actions_runs.go`: insert with a unique key, conditional state changes, claim, lease renewal, expired-lease and poll queries, and cursor listing with the folder filter from T007. Follow data-model.md `alert_action_run.org_id`, data-model.md `alert_action_run.uid`, data-model.md `alert_action_run.dedupe_key`, data-model.md `alert_action_run.action_uid`, data-model.md `alert_action_run.action_name`, data-model.md `alert_action_run.action_type`, data-model.md `alert_action_run.action_version`, data-model.md `alert_action_run.rule_uid`, data-model.md `alert_action_run.rule_title`, data-model.md `alert_action_run.instance_key`, data-model.md `alert_action_run.labels`, data-model.md `alert_action_run.episode_uid`, data-model.md `alert_action_run.requester_type`, data-model.md `alert_action_run.requester_uid`, data-model.md `alert_action_run.requester_name`, data-model.md `alert_action_run.created_at`, data-model.md `alert_action_run.updated_at`, data-model.md `alert_action_run.owner` and data-model.md `alert_action_run.lease_until`. Add `TestIntegrationActionRunStore` in `response_actions_runs_test.go`
- [ ] T032 [US1] Implement episode open, join, close, suppress and load-open in `NG/store/response_actions_episodes.go` (after T031), creating runs in the same transaction (R3). Follow data-model.md `alert_action_episode.org_id`, data-model.md `alert_action_episode.rule_uid`, data-model.md `alert_action_episode.episode_uid`, data-model.md `alert_action_episode.labels`, data-model.md `alert_action_episode.started_at`, data-model.md `alert_action_episode.ended_at` and data-model.md `alert_action_episode.resolve_suppressed`. `TestIntegrationActionEpisodeStore` in `response_actions_episodes_test.go` covers each row of R3's Opening table and concurrent replicas
- [ ] T033 [US1] Implement the non-blocking observer in `NG/actions/observer/observer.go` (after T032): per-rule merged queue, resubmission until recorded, two-evaluation close after a restart, edit/pause/delete resets, and no work for rules without attachments (R2, R3). In `observer_test.go`, using `testing/synctest`, cover a full queue, a database error, a delayed ticker for an attachment saved just before firing, NoData/Error/Recovering, and an attach-and-edit in one save
- [ ] T034 [US1] Define `ActionObserver` in `NG/schedule/schedule.go` and call it from `evaluate`, `resetState` and rule deletion in `NG/schedule/alert_rule.go`; connect the observer in `NG/ngalert.go` (after T033). In `NG/schedule/alert_rule_test.go`, assert that a blocked observer does not change evaluation timing
- [ ] T035 [US1] Implement run creation in `NG/actions/runs/create.go` (after T015, T031): render once, store the masked request, encrypt the exact request and record warnings. Follow data-model.md `alert_action_run.request`, data-model.md `alert_action_run.request_sealed`, data-model.md `alert_action_run.warnings` and data-model.md `alert_action_run.secret_version`. An invalid attachment or failed render creates a `failed` run rather than none. Test in `create_test.go`
- [ ] T036 [US1] Implement execution in `NG/actions/runs/executor.go` (after T035, T018, T010): worker pool, claim checks, retries, 5-second poll, lease expiry to `outcome_unknown`, and shutdown (R4). On completion, erase the sealed request, write the log entry and metrics, and set data-model.md `alert_action_run.response_status`, data-model.md `alert_action_run.response_headers`, data-model.md `alert_action_run.response_body`, data-model.md `alert_action_run.response_truncated`, data-model.md `alert_action_run.error`, data-model.md `alert_action_run.attempts`, data-model.md `alert_action_run.started_at`, data-model.md `alert_action_run.finished_at` and data-model.md `alert_action_run.duration_ms`. In `executor_test.go`, use `testing/synctest` for retries, a lost response that must not be retried, lease expiry and each failed check
- [ ] T037 [US1] Implement preview and test in `NG/actions/runs/test_run.go` (after T036): sample or real instance with read access to its rule, stored secrets reused only for an unchanged destination, and a run with trigger `test`. Cover in `test_run_test.go`
- [ ] T038 [US1] Define the library, test/preview, `GET /runs`, `GET /runs/{uid}` and `GET /rules/{ruleUid}/instances` endpoints from contracts/http-api.md in `NG/api/tooling/definitions/response_actions.go`; run `make` in `NG/api/tooling` and `make swagger-gen`. Implement handlers in `NG/api/api_response_actions.go`, add them to `NG/api/api.go` and `NG/api/authorization.go` (after T019, T037). Leave export and provenance to Story 7. Apply the visibility table in data-model.md, and return `404` when the feature is off or the object is not visible
- [ ] T039 [US1] Add `TestIntegrationResponseActionAPI` in `pkg/tests/api/alerting/api_response_actions_test.go` (after T038): each endpoint as Viewer, Editor and Admin, a second organization, stale version, delete while attached with hidden rules counted, destination change without secrets, and test-run visibility
- [ ] T040 [US1] Add `TestIntegrationActionEpisodeMultiReplica` in `NG/actions/observer/multi_replica_test.go` (after T034, T036): three observers on one database, 1,000 episodes with shuffled and delayed ticks, restarts and injected database errors give exactly 1,000 runs (SC-001)

**BE checkpoint**: Quickstart scenarios 1 and 2 pass through the API

### FE: library, editor, attachments and runs

- [ ] T041 [US1] Regenerate `packages/grafana-api-clients/src/clients/rtkq/legacy/endpoints.gen.ts` and the `rules.alerting` clients with `pnpm --filter @grafana/api-clients generate-apis`, then add tag invalidation and any missing body types with `enhanceEndpoints` in `UI/api/responseActionsApi.ts` (needs T038, T028 merged)
- [ ] T042 [P] [US1] Add the three permissions to `public/app/types/accessControl.ts` and a toggle-aware ability hook in `UI/hooks/abilities/useResponseActionAbility.ts`, with `useResponseActionAbility.test.tsx`
- [ ] T043 [P] [US1] Add MSW handlers in `UI/mocks/server/handlers/responseActions.ts` and register them in `UI/mocks/server/all-handlers.ts`
- [ ] T044 [P] [US1] Add a "Response actions" navigation entry, shown with the toggle and `alert.actions:read`, in `pkg/services/navtree/navtreeimpl/navtree.go`, with a case in `navtree_test.go` (BE PR)
- [ ] T045 [US1] Build the library list with search, type filter, delete confirmation and the "in use" error in `UI/response-actions/library/ActionLibraryPage.tsx`; add its route to `public/app/features/alerting/routes.tsx`. Test in `ActionLibraryPage.test.tsx` (after T041, T042, T043)
- [ ] T046 [US1] Build the action editor in `UI/response-actions/editor/ActionEditorPage.tsx` with `HttpActionFields.tsx` and `InputDefinitionsField.tsx`, and its new/edit routes in `public/app/features/alerting/routes.tsx` (after T045). Mark well-known credential headers secure by default, prompt for secrets when the destination changes, warn that no structure is protected for other body types, and warn against credentials in URLs, bodies or ordinary headers. Test in `ActionEditorPage.test.tsx`
- [ ] T047 [US1] Build the test drawer in `UI/response-actions/editor/TestActionDrawer.tsx` (after T046): sample or real instance, preview with warnings, a clear statement that a real request is sent, and status, headers and body of the response. Test in `TestActionDrawer.test.tsx`
- [ ] T048 [US1] Add attachments to the rule form (after T041): the section `UI/components/rule-editor/ResponseActionsField.tsx` in `UI/components/rule-editor/alert-rule-form/AlertRuleForm.tsx`, with fields in `UI/types/rule-form.ts`, `UI/utils/rule-form.ts`, `UI/rule-editor/formDefaults.ts`, `UI/components/rule-editor/alert-rule-form/formValuesToAppPlatform.ts` and `public/app/types/unified-alerting-dto.ts`. State that inputs are visible to everyone who can read the rule, and hide the section for recording rules. Test in `ResponseActionsField.test.tsx`, and in `UI/utils/rule-form.test.ts` that saving an untouched rule keeps its attachments, also with the toggle off
- [ ] T049 [US1] Add a Runs tab in `UI/components/rule-viewer/tabs/Runs.tsx` through `activeTab.ts` and `RuleViewer.tsx` in `UI/components/rule-viewer/`: state, trigger, instance, time and error, polling while a run is active, and the last run's status. Test in `Runs.test.tsx` (after T041)
- [ ] T050 [US1] Merge runs into the instance timeline in `UI/components/rules/state-history/LokiStateHistory.tsx`, `UI/components/rules/state-history/StateHistory.tsx` and `UI/triage/instance-details/InstanceTimeline.tsx`, using a shared hook `UI/response-actions/runs/useInstanceResponses.ts`. Runs must also show when state history is disabled. Test in `useInstanceResponses.test.tsx` (after T041)
- [ ] T051 [US1] Add `e2e-playwright/alerting-suite/response-actions.spec.ts`, following `e2e-playwright/alerting-suite/AGENTS.md`: create an action, attach it and see its run. Run `make i18n-extract` (after T047, T048, T049)

**Checkpoint**: Story 1 is usable end to end. This is the MVP

---

## Phase 4: User Story 2 - Acknowledge or silence from the notification (Priority: P1)

**Goal**: Anyone in the alert channel can acknowledge or silence one alert from the notification after confirming on a small page, without logging in.

**Independent Test**: Quickstart scenario 3. Before the library change, use links signed from the shared vectors against `describe` and `confirm`.

### Library change (separate repository)

- [ ] T052 [US2] Write shared test vectors in `NG/actions/links/testdata/vectors.json` covering keys, payloads and signatures for each operation and scope, plus invalid cases, exactly as in contracts/response-links.md
- [ ] T053 [US2] In a separate checkout of `github.com/grafana/alerting`, implement contracts/alerting-library.md: package `responselinks`, `ExtendedAlert.ResponseLinks`, the `responseLink` function, Slack and Teams buttons with limits and fallback, and the message recorder. Include its golden tests and a copy of `NG/actions/links/testdata/vectors.json`. Start this first because it has its own review and release (after T052). Never commit a `go.work` entry for the checkout

### BE: links, acknowledgements and silences

- [ ] T054 [US2] Implement organization settings in `NG/store/response_actions_settings.go` and `NG/actions/settings.go`: create the key on first use (the loser of a race reads the winner's), rotate it, and turn links on or off, with audit entries. Follow data-model.md `alert_action_org_settings.org_id`, data-model.md `alert_action_org_settings.links_enabled`, data-model.md `alert_action_org_settings.link_key` and data-model.md `alert_action_org_settings.version`. Add `TestIntegrationResponseActionOrgSettings` in `NG/store/response_actions_settings_test.go`
- [ ] T055 [P] [US2] Implement key derivation, strict decoding and signature checks (checks 1 to 5) in `NG/actions/links/token.go` (after T052). In `token_test.go`, run the vectors, then alter, remove, duplicate and add every field (SC-005)
- [ ] T056 [US2] Remove `__alert_response_ref__` from alert and alert-group responses in `NG/api/api_alertmanager.go` and from a **copy** of alerts sent to external Alertmanagers in `NG/sender/router.go`; the local Alertmanager shares the originals. Verify that state history and the notification historian configured in `NG/ngalert.go` do not record it. Test in `NG/sender/router_test.go` and `NG/api/api_alertmanager_test.go`. Must merge before or with T057
- [ ] T057 [US2] Build the annotation in `NG/actions/links/annotation.go` and add it to firing alerts where `NG/schedule/alert_rule.go` calls `state.StateToPostableAlert` (after T054, T055, T056). Read the organization key from a cache refreshed in the background, so evaluation never waits for the database; without a key, send the alert without the annotation. Test in `annotation_test.go`: omitted when resolved, when links or the feature are off; stable within a day; `buttons` only with attachments
- [ ] T058 [US2] Create the in-process `alerting-actions` identity with its built-in permissions only in `NG/actions/builtin/identity.go` (R9, T-D1); test in `identity_test.go` that it has no Admin role and no other permission
- [ ] T059 [US2] Implement response event storage in `NG/store/response_actions_events.go`: insert or claim, takeover after 30 seconds, reuse after a silence expires, and listing. Follow data-model.md `alert_response_event.org_id`, data-model.md `alert_response_event.uid`, data-model.md `alert_response_event.operation_key`, data-model.md `alert_response_event.rule_uid`, data-model.md `alert_response_event.rule_title`, data-model.md `alert_response_event.folder_uid`, data-model.md `alert_response_event.instance_key`, data-model.md `alert_response_event.labels`, data-model.md `alert_response_event.episode_started_at`, data-model.md `alert_response_event.scope`, data-model.md `alert_response_event.matchers`, data-model.md `alert_response_event.duration_seconds`, data-model.md `alert_response_event.comment`, data-model.md `alert_response_event.silence_id`, data-model.md `alert_response_event.silence_ends_at`, data-model.md `alert_response_event.claimed_at`, data-model.md `alert_response_event.user_uid`, data-model.md `alert_response_event.user_name`, data-model.md `alert_response_event.provided_name` and data-model.md `alert_response_event.via_link`. Add `TestIntegrationResponseActionEvents` in `response_actions_events_test.go`
- [ ] T060 [US2] Implement describe and confirm in `NG/actions/links/confirm.go` (after T055, T058, T059, T010): checks in the contract's order, settings read from the database, one silence per operation (R16), acknowledgement matched to the episode, attribution (an anonymous-access identity counts as not logged in), shared limits for authentic links and an in-memory limiter for failures. Apply T-D5. Test in `confirm_test.go`: each row of the Failure table, parallel confirmation creating one silence, and a forged link causing no database write
- [ ] T061 [US2] Register `POST /links/describe` and `POST /links/confirm` by hand outside the signed-in group in `NG/api/api.go`, with handlers in `NG/api/api_response_links.go` (after T060) and `Cache-Control: no-store`. Assert in `NG/api/authorization_test.go` that they are the only response-action routes without an authorization entry
- [ ] T062 [US2] Add `GET` and `PUT /settings`, `POST /settings/rotate-link-key` and `GET /rules/{ruleUid}/events` to `NG/api/tooling/definitions/response_actions.go`, `NG/api/api_response_actions.go` and `NG/api/authorization.go` (after T054, T059); regenerate with `make` in `NG/api/tooling` and `make swagger-gen`
- [ ] T063 [P] [US2] Serve `/alerting/respond` with `reqNoAuth` before `/alerting/*` in `pkg/api/api.go`, with `Referrer-Policy: no-referrer`; test in `pkg/api/response_page_test.go` that an anonymous request gets the page and other alerting routes still require login
- [ ] T064 [US2] Add `TestIntegrationResponseActionLinks` in `pkg/tests/api/alerting/api_response_links_test.go` (after T061, T062): signed vectors through both endpoints without a session, links turned off, deleted rule, rate limits, and no token in captured logs with `router_logging` on

### FE: response page

- [ ] T065 [US2] Read the token from the URL fragment into memory and strip it before `initEchoSrv()` in `public/app/app.ts`, using `UI/response-actions/respond/responseToken.ts`. Test in `responseToken.test.ts` that other pages' fragments are untouched
- [ ] T066 [US2] Build the public page in `UI/response-actions/respond/RespondPage.tsx`, with its route in `public/app/features/alerting/routes.tsx` and endpoints in `UI/api/responseLinksApi.ts` (T-D6; after T065): effect, matchers, duration, optional unverified name, one confirm button, and states for each result and failure, incomplete link and sample link. It must work on a phone and without login. Test in `RespondPage.test.tsx` that nothing is confirmed without a press and that names render as plain text
- [ ] T067 [P] [US2] Add acknowledgements and link silences to `UI/response-actions/runs/useInstanceResponses.ts` with verified or "unverified" attribution, and show the link origin in `UI/components/silences/SilenceDetails.tsx`; extend `useInstanceResponses.test.tsx`
- [ ] T068 [P] [US2] Add an org-admin section to turn links off and rotate the key in `UI/response-actions/settings/ResponseLinksSettings.tsx`, shown from `UI/Settings.tsx`; test in `ResponseLinksSettings.test.tsx`

### BE: notifications (blocked by T053)

- [ ] T069 [US2] After the library release, bump `github.com/grafana/alerting` in `go.mod` and `go.sum` and run `make update-workspace` (needs T053, T057). Add a template test in `NG/notifier/templates_test.go`: preview gives sample links and an unknown operation is an error
- [ ] T070 [US2] Render response buttons in `emails/templates/ng_alert_notification.mjml` and `emails/templates/ng_alert_notification.txt`, then rebuild `public/emails/ng_alert_notification.html` and `.txt` with the build in `emails/` (after T069; the older library's data has no `ResponseLinks` field)
- [ ] T071 [US2] Record Slack messages in `NG/store/response_actions_messages.go`, following data-model.md `alert_response_message.message_key`, data-model.md `alert_response_message.org_id`, data-model.md `alert_response_message.rule_uid`, data-model.md `alert_response_message.instance_key`, data-model.md `alert_response_message.episode_started_at`, data-model.md `alert_response_message.integration_uid`, data-model.md `alert_response_message.channel` and data-model.md `alert_response_message.message_ts`. Pass the recorder from `NG/notifier/alertmanager.go` and post threaded follow-ups from `NG/actions/links/slack.go` (R8; after T069, T060). A failed follow-up never affects the confirmation. Test in `slack_test.go` that names and comments cannot mention anyone
- [ ] T072 [US2] Extend `pkg/tests/api/alerting/api_notification_channel_test.go` (after T070, T071): Slack, Teams, email and webhook for one alert, a group of 6, a resolved alert, and a rule without attachments whose output is unchanged

**Checkpoint**: Links work through the API and page. Buttons appear once T069 is merged

---

## Phase 5: User Story 3 - Run an action on demand (Priority: P2)

**Goal**: A responder who can edit the rule runs a manual action from Grafana or a notification and sees the result.

**Independent Test**: Quickstart scenario 4: an Editor's run succeeds once even if submitted twice; a Viewer is refused on every route.

- [ ] T073 [US3] Implement manual runs and their preview in `NG/actions/runs/manual.go`: edit access, Manual attachment, instance belongs to the rule and is firing, and idempotent `confirmationId`. Test each refusal and a parallel double submit in `manual_test.go`
- [ ] T074 [US3] Add `POST /runs`, `POST /runs/preview` and the caller's runnable actions on `GET /rules/{ruleUid}/instances` to `NG/api/tooling/definitions/response_actions.go`, `NG/api/api_response_actions.go` and `NG/api/authorization.go`; regenerate with `make` in `NG/api/tooling` and `make swagger-gen` (after T073)
- [ ] T075 [US3] Lift T-D5: list manual actions in `NG/actions/links/annotation.go` and handle `run` in `NG/actions/links/confirm.go` with login required, all checks of T073, trigger `link`, and nothing about the alert shown before login. Extend `confirm_test.go` (after T073, T060)
- [ ] T076 [US3] Add `TestIntegrationResponseActionManualRuns` in `pkg/tests/api/alerting/api_response_actions_runs_test.go` (after T074, T075): Viewer, anonymous, no folder access, unattached or Automatic action, foreign instance, and resolved instance
- [ ] T077 [US3] Regenerate `packages/grafana-api-clients/src/clients/rtkq/legacy/endpoints.gen.ts` (needs T074 merged) and extend `UI/api/responseActionsApi.ts`
- [ ] T078 [US3] Build the **Run action** menu and confirmation dialog, with rendered request, warnings and live result, in `UI/response-actions/runs/RunActionButton.tsx`. Generate `confirmationId` once per dialog and hide the control without permission. Test in `RunActionButton.test.tsx` (after T077)
- [ ] T079 [US3] Place it in `UI/components/rules/AlertInstancesTable.tsx`, `UI/rule-list/components/RuleActionsButtons.V2.tsx`, `UI/components/rules/RuleActionsButtons.tsx` and `UI/triage/instance-details/InstanceDetailsDrawer.tsx`; extend `UI/components/rules/RuleActionsButtons.test.tsx` (after T078)
- [ ] T080 [US3] Support `run` in `UI/response-actions/respond/RespondPage.tsx`: keep the token in `sessionStorage` only while logging in, then confirm and show the result. Extend `RespondPage.test.tsx` (after T077, T066)

**Checkpoint**: Stories 1 to 3 work independently

---

## Phase 6: User Story 4 - Require approval for risky actions (Priority: P2)

**Goal**: Runs of a protected action wait for a quorum of distinct eligible people and execute exactly what they were shown, once.

**Independent Test**: Quickstart scenario 5 with quorum 2, including self, repeated and simultaneous approval, expiry, and edits while pending.

- [ ] T081 [US4] Implement votes in `NG/store/response_actions_approvals.go` as the single transaction in R5, following data-model.md `alert_action_run_approval.org_id`, data-model.md `alert_action_run_approval.run_id`, data-model.md `alert_action_run_approval.user_uid`, data-model.md `alert_action_run_approval.user_name`, data-model.md `alert_action_run_approval.decision`, data-model.md `alert_action_run_approval.source` and data-model.md `alert_action_run.expires_at`. `TestIntegrationActionRunApprovals` in `response_actions_approvals_test.go`: many goroutines approve, reject and expire one run at once on each database (SC-006)
- [ ] T082 [US4] Implement approve and reject in `NG/actions/runs/approve.go` (after T081): eligibility and interactive session (R5), result codes from contracts/http-api.md, immediate claim attempt, audit entries and metrics. In `approve_test.go` cover the requester, basic auth, API key, service account, JWT and a user without rule access
- [ ] T083 [US4] Start protected runs, including tests, automatic and on-resolve runs, in `pending_approval` in `NG/actions/runs/create.go`, following data-model.md `alert_action_run.quorum`; update displayed expiry in the poller in `NG/actions/runs/executor.go`; fail a run whose credential or destination changed. Extend `create_test.go` and `executor_test.go` (after T081)
- [ ] T084 [US4] Lift the approval part of T-D4 in `NG/actions/library.go` (after T082, T083), following data-model.md `alert_action.approval_required`, data-model.md `alert_action.approval_quorum` and data-model.md `alert_action.approval_receiver`. In `library_test.go`, check every kind of protected change by an Editor, including through a stale version
- [ ] T085 [US4] Send approval requests through the named contact point in `NG/actions/runs/notify_approvers.go` with `TestIntegration` and links to the run page, retried by the poller, following data-model.md `alert_action_run.approval_notified_at`. Test in `notify_approvers_test.go` that only one replica sends and that messages contain no secret (after T083)
- [ ] T086 [US4] Add `POST /runs/{uid}/approve` and `/reject`, and the pending state and approvals in run responses, to `NG/api/tooling/definitions/response_actions.go`, `NG/api/api_response_actions.go` and `NG/api/authorization.go`; regenerate with `make` in `NG/api/tooling` and `make swagger-gen`. Add `TestIntegrationResponseActionApprovals` in `pkg/tests/api/alerting/api_response_actions_approvals_test.go` (after T082, T084, T085)
- [ ] T087 [US4] Regenerate `packages/grafana-api-clients/src/clients/rtkq/legacy/endpoints.gen.ts` (needs T086 merged) and extend `UI/api/responseActionsApi.ts`
- [ ] T088 [P] [US4] Add approval settings (required, quorum, contact point) to `UI/response-actions/editor/ApprovalFields.tsx`, disabling protected fields with a reason for people who cannot approve; test in `ApprovalFields.test.tsx` (after T087)
- [ ] T089 [P] [US4] Build the run page in `UI/response-actions/approval/RunPage.tsx` with a login-protected route in `public/app/features/alerting/routes.tsx`: masked request, requester, current alert state, approvals so far, and Approve and Reject with confirmation and all result messages. Test in `RunPage.test.tsx` (after T087)
- [ ] T090 [US4] List pending runs, with a filter for those the viewer may approve, in `UI/response-actions/approval/PendingRunsPage.tsx`, linked from `UI/response-actions/library/ActionLibraryPage.tsx`; test in `PendingRunsPage.test.tsx` (after T089)

**Checkpoint**: No protected run can execute without its quorum

---

## Phase 7: User Story 5 - Follow and debug what ran (Priority: P2)

**Goal**: Anyone who can read the rule can see what ran and why it failed, and reproduce the request safely.

**Independent Test**: Quickstart scenario 6 with succeeded, failed, rejected and expired runs.

- [ ] T091 [US5] Implement batched retention in `NG/actions/cleanup.go` (R20) and add a job to `pkg/services/cleanup/cleanup.go`. Runs of an open episode stay. `TestIntegrationResponseActionRetention` in `NG/actions/cleanup_test.go` checks all tables, and that an episode longer than the retention period gets no second run
- [ ] T092 [P] [US5] Add `TestIntegrationResponseActionSecretLeak` in `pkg/tests/api/alerting/api_response_actions_secrets_test.go`: a target echoes a planted secret in each encoding; search every table, API response, export and log line (SC-007)
- [ ] T093 [P] [US5] Add `TestIntegrationResponseActionRunVisibility` in `pkg/tests/api/alerting/api_response_actions_visibility_test.go`: runs across folders, a moved rule, a deleted rule, all filters, and page sizes counting only visible runs
- [ ] T094 [P] [US5] Implement shell-safe **Copy as curl** in `UI/response-actions/curl.ts` with placeholders for masked values. In `curl.test.ts` cover `$()`, backticks, quotes, newlines, a value starting with `@` or `-`, and the quickstart payload
- [ ] T095 [US5] Build run detail in `UI/response-actions/runs/RunDetails.tsx`: trigger, approvals, request, response, duration, error with an explanation for each error code, warnings for empty values, and copy as curl. Open it from the Runs tab, the timeline and, if T089 is done, `UI/response-actions/approval/RunPage.tsx`. Test in `RunDetails.test.tsx` (after T094)
- [ ] T096 [US5] Build the organization-wide Runs page with rule, action and state filters and cursor pagination in `UI/response-actions/runs/RunsPage.tsx`, with its route in `public/app/features/alerting/routes.tsx` and a tab or link from `UI/response-actions/library/ActionLibraryPage.tsx`; test in `RunsPage.test.tsx` (after T095)

**Checkpoint**: Every run is findable and explained

---

## Phase 8: User Story 6 - Respond inside Grafana itself (Priority: P3)

**Goal**: Actions can silence, annotate or pause, and org admins can define limited Grafana API requests, all independent of the author's account.

**Independent Test**: Quickstart scenario 7. Editors gain nothing through any Grafana action.

- [ ] T097 [US6] Implement Create silence, Add annotation and Pause rule in `NG/actions/builtin/{silence.go,annotation.go,pause.go}`, limited in code to the triggering instance or rule, following data-model.md `alert_action.settings.grafana_silence.duration`, data-model.md `alert_action.settings.grafana_silence.comment`, data-model.md `alert_action.settings.grafana_annotation.text` and data-model.md `alert_action.settings.grafana_annotation.tags`. Execute them from `NG/actions/runs/executor.go`. Test in `builtin_test.go`, including pausing a provisioned rule and a deleted author (after T058, T036)
- [ ] T098 [US6] Implement identity grants in `NG/actions/builtin/grants.go`: permanent denials (R9), and the granting admin must hold each permission, following data-model.md `alert_action_org_settings.identity_permissions`. Write audit entries. Test every denied prefix in `grants_test.go` (after T058, T054)
- [ ] T099 [P] [US6] Add an authn client that recognizes only an unexported context key in `pkg/services/authn/clients/alerting_actions.go` and register it in `pkg/services/authn/authnimpl/registration.go`; prove in `alerting_actions_test.go` that no header or cookie can activate it
- [ ] T100 [US6] Implement in-memory Grafana API requests in `NG/actions/builtin/grafana_api.go` with granted permissions only, all path, header, query and attachment denials from R9 (checked after decoding), and the handler injected after server construction in `pkg/server/server.go`. Follow data-model.md `alert_action.settings.grafana_api.method`, data-model.md `alert_action.settings.grafana_api.path` and data-model.md `alert_action.settings.grafana_api.body`. Check whether `/apis/*` honors the granted permissions; if not, refuse those paths. Test encoded and dot-segment paths in `grafana_api_test.go` (after T098, T099)
- [ ] T101 [US6] Lift the type part of T-D4 in `NG/actions/library.go`: org admin required to create, change, test or preview `grafana_api`, through every write path. Hide `grafana_api` response bodies from everyone but org admins in `NG/api/api_response_actions.go`. Extend `library_test.go` (after T097, T100)
- [ ] T102 [US6] Add `GET` and `PUT /identity` to `NG/api/tooling/definitions/response_actions.go`, `NG/api/api_response_actions.go` and `NG/api/authorization.go`; regenerate with `make` in `NG/api/tooling` and `make swagger-gen`. Add `TestIntegrationResponseActionGrafanaActions` in `pkg/tests/api/alerting/api_response_actions_grafana_test.go` for Editor escalation attempts, exceeded grants and a removed author (after T101)
- [ ] T103 [US6] Regenerate `packages/grafana-api-clients/src/clients/rtkq/legacy/endpoints.gen.ts`, then add the four Grafana action types in `UI/response-actions/editor/GrafanaActionFields.tsx`, with the API request type offered only to org admins, and the grants editor in `UI/response-actions/settings/IdentityPermissions.tsx`. Test in `GrafanaActionFields.test.tsx` and `IdentityPermissions.test.tsx` (needs T102 merged)

**Checkpoint**: Grafana actions work after their author leaves, within granted limits

---

## Phase 9: User Story 7 - Manage and roll out safely (Priority: P3)

**Goal**: Actions and attachments are managed as code, and operators control and monitor the feature.

**Independent Test**: Quickstart scenario 8.

- [ ] T104 [US7] Add provenance (resource type `responseAction`), `X-Disable-Provenance` and read-only handling of provisioned actions in `NG/actions/library.go` and `NG/api/api_response_actions.go`; extend `NG/actions/library_test.go`
- [ ] T105 [US7] Provision `responseActions` and `deleteResponseActions` in `pkg/services/provisioning/alerting/{response_actions_types.go,response_actions_provisioner.go}` through the library service, in the order and with the variable expansion rules in contracts/configuration.md. Wire it in `config_reader.go`, `types.go` and `provisioner.go`, with fixtures under `testdata/response_actions/` and tests in `response_actions_provisioner_test.go` (after T104)
- [ ] T106 [US7] Add the two export endpoints for YAML, JSON and HCL to `NG/api/tooling/definitions/response_actions.go`, `NG/api/api_response_actions.go` and `NG/api/compat/compat.go`, plus the `response_action` HCL block on rule exports. Secure values are omitted. Extend `NG/api/api_provisioning_test.go`, and import a YAML export in a round-trip test (after T104)
- [ ] T107 [US7] Regenerate `packages/grafana-api-clients/src/clients/rtkq/legacy/endpoints.gen.ts` (needs T106 merged). Show provisioned actions as read-only and add export in `UI/response-actions/library/ActionLibraryPage.tsx` and `UI/response-actions/editor/ActionEditorPage.tsx`; extend their tests
- [ ] T108 [P] [US7] Register the usage statistics from contracts/configuration.md in `NG/actions/usage_stats.go`, with `usage_stats_test.go`
- [ ] T109 [P] [US7] Add `TestIntegrationResponseActionOperatorControls` in `pkg/tests/api/alerting/api_response_actions_operator_test.go`: a denied range and a redirect into it, the per-organization run cap across two services sharing a database, and disabling the feature with runs pending, approved and links outstanding, then enabling it again with data intact
- [ ] T110 [US7] Read `docs/AGENTS.md`, then document the feature, response links (including that anyone holding a link can use it), approvals and operator settings under `docs/sources/alerting/response-actions/`. Include that the proxy must also be restricted, that Cloud must block private ranges, and that cloud migration does not copy attachments
- [ ] T111 [P] [US7] Add recipes for AWX, Rundeck, Jenkins, GitHub and Kubernetes under `docs/sources/alerting/response-actions/recipes/`
- [ ] T112 [P] [US7] Update reference pages: `docs/sources/setup-grafana/configure-grafana/_index.md`, `docs/sources/administration/roles-and-permissions/access-control/rbac-fixed-basic-role-definitions/index.md`, `docs/sources/alerting/set-up/provision-alerting-resources/file-provisioning/index.md` and, for `responseLink`, `docs/sources/alerting/configure-notifications/template-notifications/reference.md`

**Checkpoint**: The feature can be managed as code and operated

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T113 Add `TestIntegrationResponseActionRoleMatrix` in `pkg/tests/api/alerting/api_response_actions_roles_test.go`: every endpoint and write path as each role, so a new route without a case fails the test (SC-008)
- [ ] T114 [P] Extend `e2e-playwright/alerting-suite/response-actions.spec.ts` with a manual run, an approval by a second user, and a silence from a signed link without a session
- [ ] T115 [P] Run the load check in `specs/001-alert-response-actions/quickstart.md` with 60 unresponsive targets, toggle on and off, and fix any effect on evaluation or notification timing in `NG/actions/` (SC-002, SC-010)
- [ ] T116 Run `make gen-go gen-feature-toggles gen-apps swagger-gen i18n-extract`, `make lint-go`, `pnpm typecheck` and `pnpm lint`, and commit any generated differences, for example in `public/openapi3.json`
- [ ] T117 Run `make test-go-integration-postgres` and `make test-go-integration-mysql` for the new tests in `NG/store/` and `pkg/tests/api/alerting/`, and fix differences between databases
- [ ] T118 Prepare the security review of `NG/actions/links/` and `NG/actions/outbound/` (R7, R10) and the Access Control review of `NG/actions/builtin/` (R9). Resolve the findings before the preview
- [ ] T119 Run all eight scenarios in `specs/001-alert-response-actions/quickstart.md` and fix what fails. Scenario 3 needs T069

---

## Dependencies & Execution Order

### Phase dependencies

- **Setup** has no dependencies. **Foundational** depends on Setup and blocks all stories.
- **Polish** depends on the stories being delivered.

### User story dependencies

```text
Foundational ──> US1 ──┬──> US2 ──> (notification buttons, after T069)
                       ├──> US3 ···> Run links need US2 (T060, T066)
                       ├──> US4
                       ├──> US5
                       ├──> US6 ···> needs T058 and T054 from US2
                       └──> US7
```

- **US1** needs only Foundational.
- **US2** needs attachments (T022) and episodes (T032) from US1. Its library task T053 needs only T052, so start both immediately.
- **US3** needs run execution from US1. T075 and T080 also need US2; the rest does not.
- **US4** and **US5** need only US1. Approve and Reject are ordinary links to the run page, so US4 does not need the library change.
- **US6** needs US1 plus two US2 tasks, which can be done early.
- **US7** needs US1. Its operator test T109 also covers approvals and links, so add those cases when US2 and US4 exist.

### External blocker

T053 happens in another repository. If it is not available, leave T053, T069, T070, T071 and T072 unchecked and continue: nothing outside US2 depends on them except quickstart scenario 3.

### Rules that must not be broken

1. T029 passes before attachments are exposed in the UI (T048).
2. T056 merges before or with T057.
3. T-D4 is lifted only by T084 and T101, after enforcement exists.
4. BE and FE changes go in separate PRs; an FE PR needs its API deployed.
5. `git push` needs explicit human approval.

### Files shared by several stories

`NG/api/tooling/definitions/response_actions.go` and its generated files, `NG/api/api_response_actions.go`, `NG/api/authorization.go`, `NG/actions/library.go`, `public/app/features/alerting/routes.tsx` and the generated legacy client are edited by several stories. Different stories can run in parallel, but merge these edits one at a time and regenerate after each merge.

---

## Parallel Examples

**Foundational**, after T004 and T005: T006, T007, T008, T009, T010, T011

**User Story 1**

```text
Track A (requests):     T014, T016, T017 together, then T015 and T018
Track B (attachments):  T021 -> T022 -> T024 -> T025; T026, T027, T028 together
Track C (runs):         T031 -> T032 -> T033
Join:                   T035 -> T036 -> T037 -> T038
FE:                     T042, T043, T044 together; T048, T049, T050 by different people
```

**User Story 2**: T053 in its own repository, while T055, T054, T058 and T059 proceed here; T063 at any time

**User Story 3**: T079 and T080 after T078 and T077

**User Story 4**: T088 and T089

**User Story 5**: T092, T093 and T094

**User Story 6**: T099 alongside T097 and T098

**User Story 7**: T108, T109, T111 and T112

---

## Implementation Strategy

### MVP first

1. Complete Setup, Foundational and User Story 1 (T001 to T051).
2. **Stop and validate** with quickstart scenarios 1 and 2.
3. Start T052 and T053 at the same time as Setup, because the library's review and release take the longest to control.

### Incremental delivery

| Increment | Adds |
|---|---|
| US1 | Automatic HTTP actions with a run record |
| US2 | Acknowledge and silence links, then buttons |
| US3 | Runs on request |
| US4 | Approvals |
| US5 | Full run detail, organization-wide list and retention. Complete T091 before any long-lived environment turns the toggle on |
| US6 | Grafana actions |
| US7 | Management as code, statistics and documentation |

### Not covered by tasks here

- The Terraform provider and Mimir's library upgrade are delivered in their own repositories.
- Turning the toggle on by default is a separate change for 13.5.
- SC-003, SC-011, SC-012 and the usability part of SC-009 are measured with people after delivery.
- The spec's decisions D1 to D11 still need the PRD owner's confirmation.
