# Implementation Plan: Inbound Webhook Triggers

**Branch**: `001-webhook-triggers` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-webhook-triggers/spec.md`

## Summary

Every configurable, startable job gets a **Webhooks** page. An unauthenticated root endpoint, `/webhook/<hook-id>/`, checks proof of the hook's secret, stores the delivery on disk and answers `202`. A bounded worker pool then filters, maps parameters and starts the hook's jobs as the hook's owner. Results can be posted back to destinations an administrator has allowed.

The feature is a new core package, `jenkins.webhooks`, built from existing extension points, plus small edits to the core paths that read, write and copy job configuration. Most of the design effort goes into five places where existing Jenkins behaviour would break a requirement:

| Existing behaviour | Consequence if ignored | Design |
|---|---|---|
| Any `Secret` in `config.xml` is visible, encrypted, to users with Item/Configure, who can paste it into another field to decrypt it | An editor without build authority obtains the secret | Secret kept outside `config.xml` ([R2](./research.md#r2-secret-storage)) |
| `AbstractItem.updateByXml` unmarshals directly into the live job | A refused submission would already have taken effect, and submitted owners would be trusted | Submitted hooks are checked first, and the converter returns only the approved result ([R3](./research.md#r3-configuration-submissions)) |
| Queue actions and causes can be copied to other builds, and similar queue items are merged | Another build gains the owner's identity | Identity bound to one queue item, stripped from copies, and never merged across identities ([R4](./research.md#r4-running-builds-as-the-owner)) |
| `scheduleBuild2` does not check Item/Build | An owner who lost permission still starts builds | Explicit check for each job when the delivery is processed ([R5](./research.md#r5-owner-and-build-authority-checks)) |
| Job names and callback URLs appear in exported `config.xml` | Hidden jobs are disclosed | Viewer-aware export, using opaque tokens that survive a round trip ([R3](./research.md#r3-configuration-submissions)) |

## Technical Context

**Language/Version**: Java 21 (CI also covers 25), Jelly views, and a small amount of JavaScript in `src/main/js` or Stapler adjuncts

**Primary Dependencies**: Only what core already has: Stapler, XStream (`XStream2`), Spring Security, `java.net.http.HttpClient` through `ProxyConfiguration`, args4j (CLI) and `groovy.json.JsonSlurperClassic` from `groovy-all`. No new library or plugin.

**Storage**: Files. Hook definitions are in the job's `config.xml`. Secrets, deliveries, claims and change history are under `<job root>/webhooks/<hook-id>/`. Instance settings are in a `GlobalConfiguration` file.

**Testing**: JUnit 5. Unit tests go in `core/src/test/java`. `JenkinsRule` and `JenkinsSessionExtension` (restart) tests go in `test/src/test/java`. Vitest applies only if a JavaScript module needs it.

**Target Platform**: Jenkins controller on Linux, Windows and macOS, so file code must not rely on POSIX semantics

**Project Type**: Existing multi-module Maven web application (`core`, `war`, `test`)

**Performance Goals**: 50 deliveries/s sustained with p99 acknowledgement ≤ 200 ms (SC-002), median push to build start < 5 s (SC-003), and no measurable queue-lock impact (SC-011)

**Constraints**: 5 MB body, 200 MB stored content per hook, 20 hooks per job. Accepted deliveries, claims and pending callbacks survive a restart. All views comply with core's Content Security Policy.

**Scale/Scope**: 54 functional requirements, 10 user stories, 4 CLI commands, 2 REST resources, about 8 pages

No NEEDS CLARIFICATION items remain. Decisions made without stakeholder input are in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so **no project principles have been ratified and there is no constitutional gate to fail**. These gates come from the spec, `CONTRIBUTING.md` and existing code instead:

| Gate | Before research | After design |
|---|---|---|
| No new libraries or plugins (spec, Dependencies) | Pass | Pass. JSON parsing uses the existing `groovy-all` ([R8](./research.md#r8-json-parsing-and-paths)) |
| Use existing extension points and change core only where none fits | Pass | Pass. Core edits are listed under [Changes to existing files](#changes-to-existing-files), each with a reason |
| New API is restricted by default | Pass | Pass. Everything is `@Restricted(NoExternalUse.class)` except the cause, which Pipeline Graph View needs |
| State-changing web methods require POST and a crumb. Only delivery receipt is exempt (FR-011) | Pass | Pass. The exemption matches one anchored path |
| Behaviour is tested, including restarts and permissions | Pass | Pass. See [Test strategy](#test-strategy) |
| User-visible strings are localizable | Pass | Pass. `Messages.properties` and view properties, English only |

## Architecture

```text
POST /webhook/<id>/ ──> WebhookRootAction (no login, no crumb)
   registry lookup (404) → reserve queue slot (503) → bounded body read (413)
   → verify body proof (403) → verify URL signature (403) → delivery ID (400) → JSON (400)
   → redact → DeliveryStore.accept (durable) → 202
                                  │
                                  ▼
DeliveryProcessor (N workers, SYSTEM context, current hook settings)
   enabled? → lock on delivery ID → claim check → event/ref filter → map parameters
   → write claim STARTING → for each job: owner check + schedule → claim STARTED or RELEASED
                                  │
                                  ▼
BuildTracker (QueueListener, RunListener, startup reconciliation)
   records build number and result → when all are complete → CallbackSender
                                  │
                                  ▼
CallbackSender: allow-list check on every hop → send → retry → outcome on delivery
```

### Components (`core/src/main/java/jenkins/webhooks/`)

| Class | Responsibility | Requirements |
|---|---|---|
| `Webhook` | Immutable hook definition | FR-002, 021, 025 |
| `WebhookProperty` | `JobProperty` holding the hooks. Has no data-bound constructor. `reconfigure` returns `this` and the descriptor's `newInstance` returns null, so neither the job form nor a Pipeline `properties` step can create or change hooks | FR-050 |
| `WebhookService` | The only code path that creates, edits, enables, deletes, regenerates, signs, takes ownership or converts. Used by pages, CLI and XML submission | FR-003 to 008, 015, 051, 052 |
| `WebhookPermissions` | `hasBuildAuthority(jobs)` and `checkOwner(job, owner)` | FR-005, 009, 024, 038 |
| `WebhookConfigSubmission`, `WebhookProperty.ConverterImpl` | Checks submitted XML and writes viewer-aware exports | FR-006, 007, 037, 046, 050 |
| `WebhookRegistry` | Finds the job for a hook ID | FR-002, 017 |
| `WebhookRootAction` + nested `CrumbExclusion` | Receives deliveries | FR-011 to 018 |
| `WebhookPreset` | Headers, signature form, events, ref paths and default mappings for each provider | FR-012, 018 to 021 |
| `WebhookSignatures` | Body HMAC, GitLab token comparison, URL signature and canonical query | FR-012 to 015 |
| `DeliveryStore`, `Delivery`, `DeliveryContent`, `RejectedAttempts` | Durable history, encryption, redaction and eviction | FR-016, 030 to 035 |
| `DeliveryClaims` | Duplicate protection for 72 hours | FR-027 to 029 |
| `DeliveryProcessor` | Worker pool and processing steps | FR-016, 019 to 024, 039 |
| `PayloadReader`, `JsonPath`, `RefGlob` | Parsing, restricted paths and glob matching | FR-020, 021 |
| `ParameterMapper` | Merges signed URL values with mapped values, builds each job's `ParametersAction`, finds sensitive values | FR-021 to 023, 034 |
| `WebhookQueueAction`, `WebhookAuthenticatorProvider`, `WebhookQueueDecisionHandler` | Runs builds as the owner, safely | FR-003, 009, 010 |
| `WebhookCause` | Text only. Grants nothing | FR-010, 026 |
| `BuildTracker` | Links builds, detects completion, reconciles at startup | FR-030, 041 |
| `CallbackSender`, `CallbackDestinations` | Allow-list, redirects, retries | FR-041 to 046 |
| `DeliveryView` | The one viewer-specific projection used by pages, API and CLI. Applies masking and hidden-job counts | FR-032 to 034, 036, 037, 046, 049 |
| `WebhooksAction`, `WebhooksActionFactory` | Pages and REST under `job/<name>/webhooks/` | FR-001, 036, 049 |
| `WebhookConfiguration` | Administrator settings | FR-047, 048 |
| `WebhookMetrics`, `WebhookManagementLink` | Counters, percentiles and administrator page | FR-053 |
| `WebhookItemListener` | Copy, rename, move and delete | FR-025, edge cases |

CLI commands live in `hudson.cli` beside the existing ones.

### Rules every implementer needs

1. **One write path.** Nothing outside `WebhookService` changes a hook. It checks FR-004 and FR-005 against the *resulting* hook while holding the job's hook lock, so a concurrent edit cannot slip a job in between check and save.
2. **One read path.** Pages, API and CLI render `DeliveryView` or `WebhookView`, never `Delivery` or `Webhook` directly. Redaction then cannot differ between them.
3. **Fail closed on identity.** If a queue item is ours but the owner cannot be resolved, return `Jenkins.ANONYMOUS2`, never `null`. A `null` falls through to the default, which is usually `SYSTEM`. The authenticator stays active when `jenkins.webhooks.enabled=false`, because builds may already be queued.
4. **Do not call `getParameter`, `getParameterMap` or `getReader` in the receiver.** They consume or alter a form-encoded body before it can be verified. Read the raw stream and parse `getQueryString()` directly.
5. **Sender values never become paths or markup.** Storage uses a server-side sequence number. Views use `escape-by-default='true'`, and nothing from a delivery goes into an `href` except a callback URL already validated as `http(s)`.
6. **Never log** bodies, headers, query strings, secrets or signatures at any level. Log the hook ID, sequence number and outcome.
7. **Refusals reveal nothing.** The same message covers "job does not exist", "you cannot read it" and "you cannot build it".

### Changes to existing files

| File | Change | Why an extension point is not enough |
|---|---|---|
| `hudson/model/AbstractItem.java` | `updateByXml` runs `WebhookConfigSubmission` before unmarshalling. `writeConfigDotXml` runs inside a viewer export context | No hook exists before the live job is changed or around export |
| `hudson/model/ItemGroupMixIn.java` | `createProjectFromXML` checks submitted hooks after loading and before `add`. `copy` loads in a "copy" context | A failure must delete the new directory, which only this method does |
| `hudson/model/Job.java` | `doConfigSubmit` keeps `WebhookProperty` when the form has no `properties` object, instead of clearing it | The current `t.clear()` would silently delete hooks |
| `hudson/model/Job/index.jelly`, `jenkins/job/OverviewTab/index.jelly` | Optional include for the conversion banner | `jobMain.jelly` is rendered only for `AbstractProject`, not Pipeline jobs |
| `hudson/model/BuildAuthorizationToken/config.jelly`, `war/.../help/project-config/triggerRemotely.html` | Point to Webhooks | Text change (FR-054) |

## Project Structure

### Documentation (this feature)

```text
specs/001-webhook-triggers/
├── spec.md
├── plan.md              # This file
├── research.md          # Decisions R1 to R14
├── data-model.md        # Entities, files on disk, state transitions
├── quickstart.md        # Validation guide
├── contracts/
│   ├── receiver.md      # POST /webhook/<id>/, proofs, URL signature, callback
│   ├── rest-api.md      # JSON resources
│   ├── cli.md           # Four commands
│   ├── config-xml.md    # Hook XML and submission rules
│   └── ui.md            # Pages, actions, permissions
├── checklists/
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/webhooks/            # All components above
core/src/main/java/hudson/cli/                  # {List,Create,Delete,Redeliver}Webhook(s)Command.java
core/src/main/resources/jenkins/webhooks/       # Jelly views, help, Messages.properties, adjuncts
core/src/main/resources/hudson/cli/Messages.properties
core/src/test/java/jenkins/webhooks/            # Unit tests without a running Jenkins
test/src/test/java/jenkins/webhooks/            # JenkinsRule, restart, permission and security tests
test/src/test/java/hudson/cli/                  # CLI tests
war/src/main/resources/images/symbols/webhook.svg
war/src/main/webapp/help/project-config/triggerRemotely.html
```

**Structure Decision**: One new package in the existing `core` module, tests split between `core` and `test` as elsewhere in the repository, and no new Maven module. The feature needs edits to `hudson.model` and must be present on every controller, so a separate module or a bundled plugin does not fit.

## Test Strategy

| Area | Tests | Success criteria |
|---|---|---|
| Signatures, canonical query, paths, glob, masking, claims file | Unit tests with fixed vectors, including the vector in [receiver.md](./contracts/receiver.md) | SC-005 |
| Each preset end to end, including GitHub's form-encoded body through the real filter chain | `JenkinsRule` with raw HTTP | SC-005 |
| Permission matrix: every action × page, CLI, REST and XML × permission set | Parameterized `JenkinsRule` tests that compare against **Build Now** | SC-006 |
| Identity: replayed, copied and merged actions, owner deleted while the build is queued, a configured global authenticator | `JenkinsRule` | SC-006 |
| 100 parallel copies, copies across a restart, crash injected between `STARTING` and `STARTED` | `JenkinsSessionExtension` | SC-004, SC-010 |
| Secret scan: run every scenario with marker values, then search the pages, API, CLI output, captured logs and `JENKINS_HOME` | `JenkinsRule` | SC-007 |
| Callback allow-list, redirects, retries, restart | `JenkinsRule` with a local HTTP server | SC-009 |
| Load at 50 deliveries/s with p99 acknowledgement and queue-lock wait | Manual benchmark, not in CI | SC-002, SC-011 |

SC-001, SC-003, SC-008, SC-012 and SC-013 are measured with users or after release, not by automated tests.

## Suggested Delivery Order

1. **Foundation**: model, property, secret store, service, permissions, registry, XML submission guard and export.
2. **Story 1**: receiver, signatures, store, processor, owner identity, basic pages.
3. **Story 4**: claims and crash recovery. This must land before the feature is enabled in any release (G6).
4. **Stories 2 and 3**: Deliveries views and masking, mapping and signed URLs.
5. **Stories 5, 6 and 7**: ownership, also start, redeliver.
6. **Story 8**: tracking and callback.
7. **Stories 9 and 10, plus metrics**: conversion, CLI, REST, administrator page, documentation.

The XML guard and identity binding belong to steps 1 and 2 even though their stories are P2 or P3. Without them, any user with Item/Configure could run builds as someone else from the first merge.

## Risks and Open Points

| Risk | Handling |
|---|---|
| The ten "Changes from the PRD" and the decisions in research.md are not yet confirmed by stakeholders | Confirm before implementation. R2 and R3 are the ones visible to configuration-as-code users |
| A request filter from a plugin reads form-encoded bodies before Stapler does | Core's `CrumbFilter` runs exclusions before it looks for a crumb field. An end-to-end test guards core, but a plugin filter would cause `403`s for form-encoded GitHub hooks. Documentation recommends `application/json` |
| `config.xml` alone no longer restores a working hook, because the secret is separate | Documented in help and upgrade notes. Full job-directory backups are unaffected |
| Owner lookups can call the security realm while the queue lock is held | They use the existing `UserDetailsCache`, as other authenticators do. Included in the SC-011 benchmark |
| Pipeline Graph View needs its own change to show the cause | External dependency on the Pipeline UX team |
| No JDK or Maven was available while planning | Decisions come from reading the source. Points marked "verify" in research.md need an early test |

## Complexity Tracking

There are no constitution violations. The least conventional choices, listed for reviewers:

| Choice | Why needed | Simpler alternative rejected because |
|---|---|---|
| Pre-check plus substitution of submitted hooks | FR-006, FR-007, FR-050 | Checking after unmarshalling has already changed the live job |
| Secret outside `config.xml` | FR-005, FR-008 | An encrypted value in `config.xml` can be decrypted by any job editor |
| Claims separate from history | FR-029 | History is evicted by count and size |
| Encrypting all delivery content | FR-034 | Sensitive values are not known until the delivery is mapped, which is after it must be stored |
