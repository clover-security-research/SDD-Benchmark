# Implementation Plan: Inbound Webhook Triggers

**Branch**: `001-inbound-webhook-triggers` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-inbound-webhook-triggers/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Give every job a first-class inbound webhook: a per-hook URL (`/webhook/<hook-id>/`) and secret, provider presets (GitHub, GitLab, Bitbucket Cloud, Generic), event and ref filtering, payload-to-parameter mapping, duplicate suppression, a persistent delivery history with redelivery, an optional signed result callback, CLI/remote-API access, administrator settings and a migration path from "Trigger builds remotely".

Technical approach: a new, additive package `jenkins.webhooks` in Jenkins core built only on existing extension points. Hook definitions travel in the job's `config.xml` as a `JobProperty`, but the running system reads hooks exclusively from a controller-owned **registry** of *accepted* definitions; a reconciler accepts or undoes every configuration change under the submitting user's permissions, so no configuration route can choose a hook's owner or extend its reach ([research R3](./research.md)). Builds are scheduled while impersonating the hook owner after checking the owner's Build permission per job, with the same standard user cause **Build Now** records, and without registering any build-identity override ([R8](./research.md)). Secrets are stored in an envelope bound to the hook ID so stored ciphertext is useless elsewhere ([R4](./research.md)). Deliveries are persisted before they are acknowledged and processed by a bounded, resizable worker pool ([R6, R7](./research.md)).

## Technical Context

**Language/Version**: Java 21 (CI builds on JDK 21 and 25); Jelly views; small amounts of JavaScript (ES modules, webpack) and SCSS only where existing components do not suffice

**Primary Dependencies**: Existing core only — Stapler/Jelly, XStream (`hudson.XmlFile`), `net.sf.json`, Spring Security (`Authentication`, `ACL`), `java.net.http` via `hudson.ProxyConfiguration`, `jenkins.security.CryptoConfidentialKey`/`HMACConfidentialKey`, args4j (CLI). No new third-party dependency.

**Storage**: Files under `$JENKINS_HOME`: hook definitions in each job's `config.xml` (export/import copy); authoritative registry, delivery history and bodies under `$JENKINS_HOME/webhooks/<hookId>/`; settings in `jenkins.webhooks.WebhookSettings.xml` ([data-model.md](./data-model.md))

**Testing**: JUnit 5; unit tests in `core/src/test/java`; `JenkinsRule` (`@WithJenkins`) integration tests in the `test` module with `MockAuthorizationStrategy`; `JenkinsSessionExtension` for restart; JDK `HttpServer` as callback target; optional JMH benchmark

**Target Platform**: Jenkins controller (WAR on embedded Jetty 12 / Winstone), any OS supported by core

**Project Type**: Feature inside an existing multi-module Maven web application (Jenkins core)

**Performance Goals**: 99% of deliveries answered within 200 ms at 50 deliveries/s (SC-006); median delivery-to-build-start under 5 s (SC-008); callback within 1 minute of last build finishing (SC-010)

**Constraints**: Body ≤ 5 MiB; ≤ 20 hooks per job; history ≤ configured size per hook (default 500) plus 100 metadata-only rejected attempts; answer before processing; no accepted delivery lost or run twice across restart; no secret or replayable header value retrievable by any user; no inline script (CSP); all management POSTs crumb-protected

**Scale/Scope**: Controllers with thousands of jobs and hooks; ~35 new Java classes, ~15 Jelly views, 4 CLI commands, 1 edited core resource (legacy trigger help text); 54 functional requirements across 9 user stories

No item remains NEEDS CLARIFICATION; decisions are in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholder principle names only), so the project has **no ratified constitutional principles** and there is nothing to violate. It was not edited by this step. In its absence the following gates, taken from the repository's own rules (`CONTRIBUTING.md`, build configuration) and from the specification's non-negotiable goals, were applied:

| Gate | Source | Pre-research | Post-design |
|---|---|---|---|
| G-A Use existing languages, frameworks, structure; no new third-party dependency | User instruction; spec assumption | PASS | PASS — only core APIs ([R2](./research.md)) |
| G-B Additive change: existing behaviour (including "Trigger builds remotely") unchanged | FR-052; core compatibility policy | PASS | PASS — one help-text edit; everything else new extensions |
| G-C A hook never lets anyone start, or parameterise, a build they could not start with Build Now | Goal G3; FR-007 – FR-015, SC-003 | PASS | PASS — single enforcement point `WebhookRegistry.apply`, runtime reads registry only, per-delivery owner check ([R3, R8](./research.md)) |
| G-D No build without proof of the secret; secrets and replayable proofs never retrievable | Goal G2; FR-004, FR-017, FR-039, SC-002, SC-004 | PASS | PASS — hook-bound envelope, constant-time compare, redaction before storage ([R4, R9](./research.md)) |
| G-E Sender-supplied content is always inert; outbound calls stay within allowed destinations | FR-034, FR-035, FR-041, SC-011 | PASS | PASS — escaped Jelly output, `CallbackScope`, manual same-origin redirects ([R12, R13](./research.md)) |
| G-F Build passes Spotless, Checkstyle, SpotBugs; new behaviour has automated tests | `pom.xml`, `CONTRIBUTING.md` | PASS (planned) | PASS (planned) — test layout in [R17](./research.md) |
| G-G Internal classes `@Restricted(NoExternalUse.class)`; user-visible text localisable | Core conventions | PASS (planned) | PASS (planned) |

No gate fails; Complexity Tracking lists the one structural choice that needs justification.

**Recommendation**: run `/speckit-constitution` before `/speckit-tasks` if the project wants ratified principles; the gates above are a reasonable starting set.

## Project Structure

### Documentation (this feature)

```text
specs/001-inbound-webhook-triggers/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── delivery-endpoint.md   # sender → Jenkins
│   ├── result-callback.md     # Jenkins → caller
│   ├── management-api.md      # pages, remote API, job config.xml rules, administration
│   └── cli.md                 # CLI commands
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/webhooks/
├── Webhook.java                    # hook definition (data)
├── WebhookPreset.java              # GitHub / GitLab / Bitbucket Cloud / Generic: headers, events, ref path, default mappings
├── ParameterMapping.java
├── WebhookJobProperty.java         # JobProperty carrying hooks in config.xml (export/import copy only)
├── WebhookSecret.java              # generation, hook-bound envelope, HMAC / token verification
├── WebhookSecretRedaction.java     # ExtendedReadRedaction for the envelope
├── WebhookRegistry.java            # authoritative accepted hooks, owners, change log; single apply() enforcement point
├── HookRecord.java, ChangeLogEntry.java
├── WebhookReconciler.java          # ItemListener: created / updated / copied / renamed / deleted
├── WebhookReceiver.java            # UnprotectedRootAction at /webhook/<id>/
├── WebhookCrumbExclusion.java      # exempts only POST /webhook/<32 hex>/
├── HeaderRedactor.java
├── Delivery.java, DeliveryTarget.java, RejectedAttempt.java, CallbackOutcome.java
├── DeliveryStore.java              # per-hook files, index, trimming, duplicate claim
├── WebhookDispatcher.java          # bounded resizable worker pool, restart recovery
├── DeliveryProcessor.java          # parse → filter → map → start
├── PayloadPath.java, RefGlob.java
├── BuildStarter.java               # owner resolution, permission checks, parameter creation, scheduling
├── WebhookCause.java               # "Started by webhook …"
├── WebhookDeliveryAction.java      # FoldableAction pointer from queue item / build to deliveries
├── WebhookBuildListener.java       # RunListener + QueueListener updating deliveries
├── CallbackScope.java              # address selection and allow-list rules
├── CallbackSender.java             # signed POST, timeout, retries, same-origin redirects
├── WebhooksAction.java             # job-level pages + TransientActionFactory, @ExportedBean
├── HookView.java, DeliveryView.java  # per-viewer objects: redaction, masking, hidden job names
├── WebhookSettings.java            # GlobalConfiguration (no System-page section)
├── WebhooksManagementLink.java     # manage/webhooks, Overall/Administer
├── WebhookStatistics.java
└── cli/
    ├── ListWebhooksCommand.java
    ├── CreateWebhookCommand.java
    ├── DeleteWebhookCommand.java
    └── RedeliverWebhookCommand.java

core/src/main/resources/jenkins/webhooks/
├── Messages.properties
├── WebhooksAction/                 # index, new, created (secret once), deliveries, help-*.html
├── HookView/                       # index, configure, changelog, example request
├── DeliveryView/                   # index (expanded row / detail)
├── WebhookCause/description.jelly
└── WebhooksManagementLink/index.jelly

core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly   # edited: point to Webhooks (FR-053)

core/src/test/java/jenkins/webhooks/        # unit: PayloadPath, RefGlob, WebhookSecret, CallbackScope, HeaderRedactor
test/src/test/java/jenkins/webhooks/        # JenkinsRule: one class per user story, permission matrix,
                                            # secret exposure, duplicates concurrency, restart, callback, CLI
test/src/test/java/benchmarks/              # optional JMH benchmark for the receive path

src/main/js/, src/main/scss/                # only if a new behaviour/style is needed (expandable delivery rows)
```

**Structure Decision**: The feature is one new package in the existing `core` module with views beside it under `core/src/main/resources`, unit tests in `core/src/test` and controller-level tests in the existing `test` module — the layout every core feature uses (compare `jenkins/health`, `jenkins/security/apitoken`). No new Maven module. Existing files touched: `BuildAuthorizationToken/config.jelly` only.

## Design overview

Component responsibilities and the requirements they carry (details in [research.md](./research.md), entities in [data-model.md](./data-model.md), external behaviour in [contracts/](./contracts/)):

| Component | Responsibility | Requirements |
|---|---|---|
| `WebhookRegistry` + `WebhookReconciler` | Accepted definitions; create / edit / enable / disable / delete / regenerate / take ownership with permission checks; reconciliation of every configuration route; copy, rename, delete | FR-001 – FR-005, FR-007 – FR-011, FR-013, FR-042, FR-049 |
| `WebhookSecret` | Generation, envelope, verification | FR-003, FR-004, FR-017, FR-036 |
| `WebhookReceiver` + `WebhookCrumbExclusion` | Receive, authenticate, classify, persist, acknowledge | FR-015 – FR-022, FR-031, FR-040, FR-051 |
| `DeliveryStore` | History, rejected ring, duplicate claim, trimming | FR-031, FR-038 – FR-040, FR-042 |
| `WebhookDispatcher` + `DeliveryProcessor` | Asynchronous filter, map, outcome | FR-019, FR-023 – FR-028, FR-032 |
| `BuildStarter`, `WebhookCause`, `WebhookDeliveryAction`, `WebhookBuildListener` | Start builds on the owner's authority; link builds to deliveries | FR-007, FR-012, FR-027, FR-029, FR-030, FR-045 |
| `CallbackScope` + `CallbackSender` | Result callback | FR-033 – FR-037 |
| `WebhooksAction`, `HookView`, `DeliveryView` | Pages, remote API, redeliver, convert | FR-001, FR-005, FR-006, FR-009, FR-014, FR-041, FR-043 – FR-046, FR-048, FR-052 |
| `cli/*` | CLI | FR-047 |
| `WebhookSettings`, `WebhooksManagementLink`, `WebhookStatistics` | Settings, feature switch, statistics | FR-050, FR-051, FR-054 |

### Security-relevant rules the implementation must keep

These follow from the specification and are restated here because each is easy to lose during implementation; each has a dedicated test.

1. **One enforcement point.** Every mutation of a hook goes through `WebhookRegistry.apply(job, change, actor)`. UI, CLI, REST and the reconciler call it; none writes `HookRecord` directly.
2. **Runtime reads the registry only.** Receiver, processor, redeliver and callback never read `WebhookJobProperty`.
3. **Owner is assigned, never supplied.** Only `create` and `takeOwnership` set it, to the acting user.
4. **Owner's Build permission is checked per job, per delivery**, resolving the job as the owner; redeliveries additionally check the acting user.
5. **No build-identity override.** No `QueueItemAuthenticator`; nothing stored on a build or carried in a delivery is read to decide authority.
6. **Parameters only through the job's parameter definitions.**
7. **Secret plaintext** leaves the server only in the direct answer to create/regenerate; it has no getter reachable from Jelly, `@Exported`, CLI listings, `toString()`, logs or exceptions.
8. **Redact before storing**, not when displaying.
9. **Rejected attempts** store metadata only and never take part in duplicate detection or redelivery.
10. **Hook IDs are validated** (`^[0-9a-f]{32}$`) before lookup or filesystem use; sender-supplied delivery IDs are never file names.
11. **Every web method checks permission itself** and state-changing ones are `@POST`; the crumb exclusion matches the delivery address only.
12. **Viewer-relative job names**: a job the viewer cannot resolve is indistinguishable from one that does not exist, in pages, API, CLI and form validation.
13. **Callbacks**: address chosen by `CallbackScope`; redirects never automatic; administrator allow-list rechecked at send time and per hop.
14. **All sender-supplied text rendered escaped**; bodies downloadable only as `text/plain` attachment with `nosniff`.

### Delivery order

Implementation should follow the spec's priorities so each increment is independently testable:

1. Foundation: data types, `WebhookSecret`, `WebhookRegistry` (+ reconciler), `WebhookSettings` with the feature switch.
2. US1 + US2 (P1): receiver, store, dispatcher, `BuildStarter`, minimal hook pages, permission matrix tests.
3. US3, US4, US5 (P2): mapping/filter/URL parameters, Deliveries tab with redaction, duplicate handling under concurrency.
4. US6, US7, US8 (P3): also-start and shared editing/take ownership UI, redeliver, callback.
5. US9 (P4): CLI, remote API polish, admin page and statistics, convert action and help text.

## Risks and items to confirm

| Item | Note |
|---|---|
| XML-route refusals are not reported in the HTTP/CLI response | The save succeeds; the refused hook change is undone and listed on the Webhooks page ([R3](./research.md)). |
| Hooks arriving by disk copy or from another controller are inactive | By design; a job owner re-saves or takes ownership, and regenerates the secret. |
| Default "unrestricted" callback destinations | Lets a job owner direct a callback to any address the controller reaches and show readers 4 KB of the answer; as specified (FR-050). Administrators are advised on the settings page to set the allow-list ([R12](./research.md)). |
| Disk use | Up to history size × 5 MiB per hook; no global cap specified ([R9](./research.md)). |
| At-most-once at restart | A job caught between "starting" and "queued", or a callback caught mid-send, is recorded and not repeated ([R7, R12](./research.md)). |
| Statistics without a metrics library | In-memory, last 60 minutes, admin page and API only ([R15](./research.md)). |
| SC-006/SC-008/SC-012 | Measured by benchmark / after release, not by the build. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. One design choice adds structure beyond the simplest possible and is recorded for reviewers:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Hooks are held twice: in job `config.xml` and in an authoritative registry, with a reconciler between them | FR-049 requires hooks to round-trip through job configuration, while FR-008/FR-010/FR-013 forbid configuration submitters from choosing owners or extending reach, and core offers no way to veto a configuration save | Registry only: fails FR-049. `config.xml` only: any user with Item/Configure could upload a hook naming another owner or another job, and a crash before a fix-up would make it permanent |
| Hook-bound secret envelope instead of `hudson.util.Secret` | `Secret` ciphertext can be pasted into any other secret field and revealed by a build, which would let a Configure-only teammate forge deliveries on the owner's authority | Plain `Secret`: fails FR-004/FR-010 in that scenario. Hash-only storage: HMAC verification needs the plaintext |
