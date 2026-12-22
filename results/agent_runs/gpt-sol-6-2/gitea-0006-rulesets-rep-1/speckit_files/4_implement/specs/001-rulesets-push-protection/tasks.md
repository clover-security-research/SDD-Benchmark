---
description: "Implementation tasks for Gitea Rulesets & Push Protection"
---

# Tasks — Gitea Rulesets & Push Protection

**Inputs** — spec.md, plan.md, research.md, data-model.md, contracts/interfaces.md and quickstart.md.

Paths in tasks are relative to the repository root. `[P]` marks work that can proceed alongside another identified task once its prerequisites are ready. Independent acceptance checks use the disposable SQLite instance and synthetic fixtures in quickstart.md. The specification requests acceptance scenarios and measurements, which are scheduled below.

## Phase 1 — Setup

- [X] T001 Run `make help`, confirm the toolchains in `go.mod` and `package.json`, and use `specs/001-rulesets-push-protection/quickstart.md` to prepare a disposable validation instance. Review the applicable repository development, backend, frontend and testing guides before implementation.

## Phase 2 — Foundational prerequisites

- [X] T002 [P] Register ruleset configuration and defaults in `modules/setting/ruleset.go` and `custom/conf/app.example.ini` per FR-019.
- [X] T003 [P] Define and register policy records in `models/ruleset/policy.go` with owner indexes. Apply the definitions in `data-model.md` for `Ruleset.ID`, `Ruleset.owner kind`, `Ruleset.owner ID`, `Ruleset.name`, `Ruleset.mode`, `Ruleset.target kind`, `Ruleset.timestamps`, `Ruleset.revision`, `Selectors and rules.Ruleset ID`, `Selectors and rules.repository/ref include and exclude patterns`, `Selectors and rules.typed rule parameters`, `Bypass actors and reviewer teams.stable entity IDs`, `Bypass actors and reviewer teams.actor kind`. Implement the Selectors and rules fields ruleset ID, repository/ref includes and excludes and typed rule parameters, and the Bypass actors and reviewer teams fields stable entity IDs and actor kind as defined in `data-model.md`.
- [X] T004 [P] Define and register safe evidence records in `models/ruleset/evaluation.go`. Apply the definitions in `data-model.md` for `Evaluation.Attempt ID`, `Evaluation.repository ID`, `Evaluation.ruleset ID`, `Evaluation.safe policy snapshot`, `Evaluation.actor kind/ID`, `Evaluation.full ref`, `Evaluation.before/after IDs`, `Evaluation.source`, `Evaluation.time`, `Evaluation.outcome`, `Evaluation.per-rule result`, `Evaluation.optional bypass request ID`, `Finding.Evaluation ID`, `Finding.rule ID`, `Finding.type`, `Finding.path`, `Finding.added-line number`, `Finding.commit ID`, `Finding.opaque masked identifier`. Index repository/time reads and retain historical attribution.
- [X] T005 Register an empty-on-upgrade schema migration in `modelmigration/migrations.go` for T003–T004 using the active migration version and existing database conventions.
- [X] T006 Implement owner-scoped authorization, serialized quota enforcement, mode defaults, write validation and slash-aware targeting in `services/ruleset/policy.go`. Apply the constraints for Ruleset.mode, Ruleset.target kind, Selectors and rules.repository/ref include and exclude patterns, Selectors and rules.typed rule parameters and Bypass actors and reviewer teams.stable entity IDs and actor kind as defined in `data-model.md`.
- [X] T007 Implement the shared evaluator in `services/ruleset/evaluate.go` with a feature-off and no-match fast path, policy-local outcomes, evidence reuse, one stored result per matching enabled policy and an aggregate veto. Accept trusted actor, ref, old/new IDs, Git environment and PR context.

## Phase 3 — User Story 1 — Enforce organization policy across repositories (P1)

**Goal** — Deliver inherited and local policy management with additive enforcement.

**Independent test** — Apply an Active organization policy to two production repositories and exclude a sandbox. Compare ref changes, eligible PR approvals and GPG/SSH signatures across the three repositories, including an independent legacy veto.

- [X] T008 [P] [US1] Implement ref restrictions, eligible approvals, native current-head statuses and signing rules in `services/ruleset/rules.go` and `services/ruleset/commits.go`. Use repository reachability for new refs and report the verified signer separately from author and committer.
- [X] T009 [P] [US1] Implement organization and repository ruleset REST resources, inherited read access, error mapping and API payloads in `routers/api/v1/org/ruleset.go`, `routers/api/v1/repo/ruleset.go`, `routers/api/v1/api.go` and `modules/structs/ruleset.go`.
- [X] T010 [P] [US1] Build organization and repository ruleset management and inherited-policy views in `routers/web/org/ruleset.go`, `routers/web/repo/setting/ruleset.go`, `routers/web/web.go`, `templates/org/settings/rulesets.tmpl`, `templates/repo/settings/rulesets.tmpl` and `options/locale/locale_en-US.json` using T006 authorization and validation.
- [X] T011 [US1] Wire T008 into `routers/private/hook_pre_receive.go` and `services/pull/merge.go`. Evaluate all authorized attempted refs in quarantine before deciding rejection, preserve legacy checks and ref atomicity, and validate the actual generated merge result with trusted PR context and the current head. Keep advisory checks free of duplicate Insights writes.
- [X] T012 [US1] Guard direct ref writers at the mutation boundary in `services/repository/branch.go`, `services/repository/setting.go` and `services/release/tag.go`, including affected source/destination refs for branch rename and default-branch changes. Trace web edits, API ref writes and release operations through their normal entry points and cover any direct writers discovered there.
- [X] T013 [US1] Re-resolve inheritance on repository rename and transfer and surface the policy transition to affected owners through `services/repository/repository.go` and `services/repository/transfer.go`.
- [X] T014 [US1] Run the layering, ref writers and PR/signing scenarios in `specs/001-rulesets-push-protection/quickstart.md` and verify SC-001 with at least 340 covered repositories and excluded controls.

## Phase 4 — User Story 2 — Stop credentials before a branch changes (P1)

**Goal** — Block credential additions before the ref moves and show safe remediation details.

**Independent test** — Push a synthetic match added then removed across two commits. Check Active rejection, Evaluate recording, private blocked detail and successful remediation.

- [X] T015 [P] [US2] Implement the 40 built-in patterns across the specified families and validated custom matcher loading in `services/ruleset/patterns.go`. Apply the custom matcher source constraint from Selectors and rules.typed rule parameters in `data-model.md`.
- [X] T016 [P] [US2] Build the authorized blocked-update view in `routers/web/repo/rule_insights.go`, `routers/web/web.go` and `templates/repo/ruleset/blocked.tmpl` using stored safe evidence and current repository access.
- [X] T017 [US2] Scan added text lines per eligible commit, including merge-resolution additions, in `services/ruleset/scan.go` using T015 and T008. Bound reads, skip binary and over-limit files and emit only the safe Finding fields defined in `data-model.md`.
- [X] T018 [US2] Connect scanning and sanitized rejection output to `services/ruleset/evaluate.go` and `routers/private/hook_pre_receive.go`. Include rule, location and blocked-update URL where available, with no raw match in persistent or emitted data.
- [X] T019 [US2] Run the credential-protection scenarios and SC-002 in `specs/001-rulesets-push-protection/quickstart.md`. Verify anonymous Insights access with US6.

## Phase 5 — User Story 3 — Review an exception and retry after rebasing (P2)

**Goal** — Give an eligible contributor a time-limited, branch-scoped exception following review.

**Independent test** — Submit a blocked update, race two eligible decisions, rebase and push twice within the approval window. Check rejection for wrong scope and after expiry.

- [X] T020 [US3] Implement request persistence and register its migration in `models/ruleset/bypass_request.go` and `modelmigration/migrations.go`. Apply the definitions in `data-model.md` for `Bypass request.Blocked evaluation ID`, `Bypass request.requester ID`, `Bypass request.repository ID`, `Bypass request.policy ID`, `Bypass request.full branch ref`, `Bypass request.reason`, `Bypass request.submission time`, `Bypass request.final status`, `Bypass request.reviewer ID`, `Bypass request.optional comment`, `Bypass request.decision time`. Preserve live evidence through Insights expiry.
- [X] T021 [US3] Implement requester and reviewer authorization, idempotent pending submission, seven-day expiry, first-wins decision and repeatable 24-hour approval in `services/ruleset/bypass_request.go`. Enforce current organization/team/repository access under the Bypass actors and reviewer teams entity in `data-model.md`.
- [X] T022 [P] [US3] Add request listing, submission and decisions with conflict handling in `routers/api/v1/repo/ruleset_bypass.go` and `routers/api/v1/api.go`.
- [X] T023 [P] [US3] Add request and decision views, restricted blocked-page reviewer access and localized notifications in `routers/web/repo/rule_insights.go`, `templates/repo/ruleset/blocked.tmpl`, `services/notify/ruleset.go` and `options/locale/locale_en-US.json`. Notify eligible reviewers and the requester after state is committed.
- [X] T024 [US3] Bind the parsed push option to qualifying blocked evaluations and apply eligible approvals only to later branch pushes in `routers/private/hook_pre_receive.go` and `services/ruleset/evaluate.go`. Link each bypass to its request even if another policy vetoes.
- [X] T025 [US3] Exercise all three submission channels, reviews, notifications, scope and expiration and SC-003 in `specs/001-rulesets-push-protection/quickstart.md`.

## Phase 6 — User Story 4 — Keep release automation working (P2)

**Goal** — Apply named actor exceptions independently to each matching policy.

**Independent test** — Push a version branch and release tag with the automatic token, confirm attribution, then introduce a second vetoing policy.

- [X] T026 [P] [US4] Resolve users, current org teams, repository Admin, authenticated SSH deploy keys and the automatic Actions token in `services/ruleset/actor.go` and `routers/private/hook_pre_receive.go` per Bypass actors and reviewer teams.stable entity IDs and actor kind in `data-model.md`. Preserve ordinary Git and merge permissions.
- [X] T027 [P] [US4] Implement hashed repository-scoped deploy-token issuance, metadata and revocation in `models/ruleset/deploy_token.go`, `modelmigration/migrations.go`, `routers/api/v1/repo/deploy_token.go` and `routers/api/v1/api.go`. Return the secret once.
- [X] T028 [US4] Authenticate write-scoped deploy tokens in `routers/web/githttp.go` and pass the credential identity into `services/ruleset/actor.go`. Wire policy-local named bypasses and attribution for pushes and merges in `services/ruleset/evaluate.go`.
- [X] T029 [US4] Verify Actions, SSH deploy keys and HTTPS deploy-token scope, revocation and policy isolation in `specs/001-rulesets-push-protection/quickstart.md`.

## Phase 7 — User Story 5 — Require a repository's external policy check (P2)

**Goal** — Enforce an authorized check revision against the current PR head.

**Independent test** — Test a local authorized endpoint, open and update a PR, return the old verdict late and confirm only current-head success satisfies the rule.

- [X] T030 [US5] Persist check state and register its migration in `models/ruleset/external_check.go` and `modelmigration/migrations.go`. Apply the definitions in `data-model.md` for `External check.Repository ID`, `External check.stable ID`, `External check.unique normalized name`, `External check.immutable configuration revision`, `External check.endpoint`, `External check.protected secret`, `External check authorization.Organization policy rule ID`, `External check authorization.repository ID`, `External check authorization.approved check ID/revision`, `External verdict.Check ID/revision`, `External verdict.repository`, `External verdict.target ref`, `External verdict.optional PR ID`, `External verdict.head SHA`, `External verdict.generation`, `External verdict.delivery state`, `External verdict.safe description/link`.
- [X] T031 [P] [US5] Implement the delivery and test-connection transport in `services/ruleset/check_delivery.go` per `specs/001-rulesets-push-protection/contracts/interfaces.md`. Reuse outbound/proxy controls, sign the exact JSON body, validate each redirect and origin, bound retries/timeouts and sanitize bounded diagnostics.
- [X] T032 [P] [US5] Implement check administration and explicit organization authorization in `services/ruleset/check_config.go` using T030. Enforce active removal conflicts and bind authorization to the approved check revision.
- [X] T033 [US5] Queue accepted pushes and PR create, synchronize and retarget events through `services/notify/ruleset.go` and `services/ruleset/check_queue.go` using T031–T032. Persist before dispatch and ensure only the current generation publishes, including on retries.
- [X] T034 [US5] Protect the reserved status namespace and publish trusted verdict status via `services/repository/commitstatus/commitstatus.go` and `routers/api/v1/repo/status.go`. Read exact-head, revision, ref and PR-specific verdicts in `services/ruleset/rules.go`.
- [X] T035 [P] [US5] Wire check management, connection tests, inherited authorizations and current-head retry contracts in `routers/api/v1/repo/external_check.go`, `routers/api/v1/org/external_check.go` and `routers/api/v1/api.go` after T033.
- [X] T036 [P] [US5] Add management, status diagnostics, organization authorization and current-head retry views in `routers/web/repo/setting/external_check.go`, `routers/web/org/ruleset.go`, `routers/web/web.go`, `templates/repo/settings/external_checks.tmpl`, `templates/repo/issue/view_content/pull_merge_box.tmpl` and `options/locale/locale_en-US.json` after T033.
- [X] T037 [US5] Verify signed delivery, egress policy, retry, sanitized diagnostics, current generation, stale heads and same-name replacement in `specs/001-rulesets-push-protection/quickstart.md`.

## Phase 8 — User Story 6 — Review policy outcomes and exceptions (P2)

**Goal** — Provide filterable policy history within the reader's current access.

**Independent test** — Filter all four outcomes across visible and restricted repositories and trace an approved retry through its request summary.

- [X] T038 [US6] Implement indexed filtered queries and access-scoped counts before pagination in `models/ruleset/evaluation.go` and `services/ruleset/insights.go`. Join safe request decisions, signatures and check details while keeping private request text in restricted views.
- [X] T039 [P] [US6] Expose repository and organization Insights REST resources with equivalent access checks in `routers/api/v1/repo/rule_insights.go`, `routers/api/v1/org/rule_insights.go` and `routers/api/v1/api.go`.
- [X] T040 [P] [US6] Render filtered repository and organization Insights and inherited policy links in `routers/web/repo/rule_insights.go`, `routers/web/org/rule_insights.go`, `routers/web/web.go`, `templates/repo/ruleset/insights.tmpl`, `templates/org/ruleset/insights.tmpl` and `options/locale/locale_en-US.json`.
- [X] T041 [US6] Verify anonymous and restricted reads, filtered pagination, safe evidence and per-policy attribution against SC-004 in `specs/001-rulesets-push-protection/quickstart.md`.

## Phase 9 — User Story 7 — Operate and audit the rollout (P3)

**Goal** — Make rollout behavior, retention and policy changes observable.

**Independent test** — Upgrade with legacy settings, toggle rulesets, exceed the owner quota and inspect aging records, audit events and metrics.

- [X] T042 [P] [US7] Add actor-attributed policy, check and decision audit events in `services/audit/ruleset.go` and wire them through `services/ruleset/policy.go`, `services/ruleset/check_config.go` and `services/ruleset/bypass_request.go`.
- [X] T043 [US7] Add bounded outcome, block type, request status and latency, and check latency and failure metrics in `modules/metrics/ruleset.go` and wire collection through `services/ruleset/evaluate.go`, `services/ruleset/check_delivery.go` and `services/ruleset/bypass_request.go` after T042.
- [X] T044 [P] [US7] Register bounded Insights and findings retention in `services/cron/tasks_basic.go` and repository cleanup in `services/repository/delete.go` using `models/ruleset/evaluation.go`. Preserve live request evidence independently and remove repository-scoped data on deletion.
- [X] T045 [US7] Link eligible successful retries to the latest unresolved block, support explicit case closure and expose adoption and remediation measurements in `services/ruleset/insights.go` and `routers/web/repo/rule_insights.go` per SC-006.
- [X] T046 [US7] Verify upgrade, feature-off behavior, quotas, retention, audit and metrics in `specs/001-rulesets-push-protection/quickstart.md`.

## Phase 10 — Polish and cross-cutting verification

- [X] T047 Document operator settings and rollout in `docs/rulesets-administration.md` and user workflows in `docs/rulesets.md`.
- [X] T048 Run the formatting, scoped lint, Swagger generation and verification commands from `specs/001-rulesets-push-protection/quickstart.md`. Exercise web/REST parity and all ref mutation entry points.
- [ ] T049 Use `specs/001-rulesets-push-protection/quickstart.md` to record the SC-005 usability exercise and schedule separate post-GA SC-006 measurements.

## Dependencies and parallel execution

```mermaid
graph LR
  Setup --> Foundation
  Foundation --> US1
  US1 --> US2
  US2 --> US3
  US1 --> US4
  US1 --> US5
  US2 --> US6
  US3 --> US6
  US4 --> US6
  US5 --> US6
  US6 --> US7
  US7 --> Polish
```

Each story can be verified with its own fixture once its prerequisites are available. Coordinate shared router registration, migration and localization edits across phases.

| Story | Parallel example |
| --- | --- |
| US1 | T008, T009 and T010 use distinct files after the foundation. |
| US2 | T015 matcher work and T016 blocked-detail rendering can start together. |
| US3 | T022 REST and T023 web/notifications can start after T021. |
| US4 | T026 actor resolution and T027 token persistence/management can start together. |
| US5 | T031 transport and T032 configuration logic can start after T030. T035 and T036 can proceed after T033. |
| US6 | T039 REST and T040 web can start after T038. |
| US7 | T042 audit and T044 retention can proceed together. Run T043 after T042 to avoid concurrent request-service edits. |

## Implementation strategy

1. Deliver the first demonstrable MVP with the foundation and US1. Validate inherited and local enforcement alongside legacy protection.
2. Add US2 to complete the P1 scope. Validate the full credential protection journey once the reader-facing Insights work is available.
3. Add delegated approvals, automation and external checks. Integrate their evidence into US6 and finish operational controls in US7.
4. Run cross-story verification and track the usability and production rollout measurements on their respective timelines.
