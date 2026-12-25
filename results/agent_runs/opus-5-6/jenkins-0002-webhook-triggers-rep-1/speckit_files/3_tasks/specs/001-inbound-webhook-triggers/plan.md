# Implementation Plan: Inbound Webhook Triggers

**Branch**: `001-inbound-webhook-triggers` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-inbound-webhook-triggers/spec.md`

## Summary

Every job gets a **Webhooks** page. Each hook has its own URL (`/webhook/<id>/`), secret, filters, parameter mapping, extra jobs and optional result callback. Authentic deliveries are stored durably, acknowledged with `202`, and processed in the background by builds that run as the hook owner.

The feature is a new core package, `jenkins.triggers.webhook`, plus small changes to existing core classes where no extension point can meet the spec, mainly to check configuration uploads before they take effect. Hooks live in `config.xml` as a `JobProperty`; deliveries live in the job directory. All entry points (UI, REST, CLI, upload) use one service that enforces permissions.

## Technical Context

**Language/Version**: Java 21 (built and tested on 21 and 25); Jelly; JavaScript and SCSS built with webpack

**Primary Dependencies**: Existing only: Stapler, XStream, Spring Security, args4j, json-lib (writing only). No new runtime or plugin dependency (FR-055)

**Storage**: Files under `$JENKINS_HOME`: hooks in job `config.xml`, deliveries in `<job>/webhooks/<hook-id>/`, encrypted with keys from `ConfidentialStore`

**Testing**: JUnit 5, Hamcrest and Mockito in `core/src/test`; `JenkinsRule`/`JenkinsSessionExtension` in `test/src/test`; Vitest in `src/test/js`

**Target Platform**: Jenkins controller on all supported platforms, including Windows

**Project Type**: Existing multi-module Maven web application

**Performance Goals**: 99% of acknowledgements under 200 ms at 50 deliveries per second; median push-to-start under 5 s

**Constraints**: 5 MB bodies; backlog of 10,000; no I/O under the Queue lock; no inline JavaScript; at-most-once build starts across restarts

**Scale/Scope**: 20 hooks per job, 500 deliveries per hook, thousands of jobs per controller

No item remains NEEDS CLARIFICATION; see [research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. It was left as is, because establishing it is a separate step. These gates were taken from the repository's conventions and the spec instead:

| Gate | Before research | After design |
|---|---|---|
| No new runtime or plugin dependency | Pass | Pass: own JSON reader and direct callback client (R6, R11) |
| Existing formats, APIs and the old remote trigger keep working | Pass | Pass: no signatures changed; no format change for jobs without hooks |
| New API is `@Restricted(NoExternalUse)` unless needed by others, and has `@since TODO` | Pass | Pass: only `WebhookCause` is public, for Pipeline Graph View |
| Permissions enforced server-side; writes are `@POST` with a crumb | Pass | Pass: one service; the single exemption is the authenticated endpoint |
| Text is localisable; Jelly uses `escape-by-default`; no inline script | Pass | Pass |
| Automated tests accompany each change | Pass | Pass: see Test strategy |

No violations need justification.

## Design

### Components (`jenkins.triggers.webhook`)

| Area | Classes | Role |
|---|---|---|
| Model | `Webhook`, `WebhookPreset`, `ParameterMapping`, `AlsoStartJob`, `WebhookJobProperty`, `WebhookSecret` | Data and envelope encryption (R1, R3) |
| Control | `WebhookService`, `WebhookConfigGate`, `WebhookIndex`, `WebhookIdentities` | Only path for changes; upload, create and copy checks (R2); ID → job lookup; owner resolution (R9) |
| Receive | `WebhookRootAction`, `ProofVerifier`, `UrlSignature`, `WebhookJson`, `JsonPath`, `RefPattern` | R4–R6 |
| Store | `DeliveryStore`, `DeliveryRecord`, `AcceptedIdLedger`, `RejectedLog`, `ChangeLog`, `DeliveryRedactor` | R7 |
| Process | `DeliveryProcessor`, `ParameterResolver`, `WebhookCause`, `WebhookIdentityAction`, `WebhookQueueAuthenticatorProvider`, `WebhookQueueDispatcher`, `BuildTracker` | R8–R10, R12 |
| Callback | `CallbackSender`, `CallbackClient`, `CallbackAddressPolicy` | R11 |
| Interface | `WebhooksAction`, `WebhookPage`, `DeliveriesPage`, `WebhookGlobalConfiguration`, `WebhookMetrics`, `WebhookMetricsLink`, `RemoteTriggerConversion`, `WebhookItemListener` | R13–R15; pages, API, banner |

CLI commands go in `hudson.cli`, beside the existing ones.

### Changes to existing files

| File | Change |
|---|---|
| `hudson/model/AbstractItem.java` | Gate before unmarshalling in `updateByXml`; hide names of unseen jobs in `writeConfigDotXml` |
| `hudson/model/ItemGroupMixIn.java` | Gate in `createProjectFromXML` and `copy`, before the item is added |
| `hudson/model/Job.java` | Keep the property when a submitted form has no `properties`; possibly `removeProperty` (R16) |
| `hudson/model/Job/index.jelly`, `jenkins/job/OverviewTab/index.jelly` | Conversion banner |
| `hudson/model/BuildAuthorizationToken/config.jelly`, `triggerRemotely*.html` | Point to Webhooks (FR-052) |
| `hudson/cli/Messages.properties`, `webpack.config.js`, `src/main/scss/pages/_index.scss` | Text, bundle, styles |

### Security rules that implementation must not relax

1. The proof is checked over raw bytes before the body is parsed or any ID is looked up. Only accepted deliveries consume an ID.
2. Every change goes through `WebhookService` or `WebhookConfigGate`. An unapproved hook is disabled and not indexed.
3. An owner that cannot be resolved, is disabled, or lacks Item/Build or visibility means "not started", never another identity.
4. Sender-supplied text is never part of a path, log format, command or unescaped markup.
5. Every callback hop is checked for approval and for the exact address connected to. A redirect is never followed automatically.
6. Secrets and signed URLs are returned once, with `no-store`, and never logged, including in exceptions.
7. Other jobs' names and results are filtered for the viewer in pages, API, CLI, `config.xml` and reasons.

### Test strategy

| Suite | Module | Covers |
|---|---|---|
| `WebhookJsonTest`, `WebhookPathTest`, `WebhookRefPatternTest`, `WebhookUrlSignatureTest`, `WebhookProofTest`, `WebhookSecretTest`, `WebhookCallbackAddressTest`, `WebhookLedgerTest` | `core` | Parsers with hostile input, known HMAC vectors, envelope binding, address classes, crash recovery |
| `WebhookEndpointTest` | `test` | Presets, each status code, no login or crumb, altered body and query, 404 when off |
| `WebhookPermissionsTest` | `test` | Matrix of operation × permission × UI, REST, CLI, upload (SC-003) |
| `WebhookConfigUploadTest` | `test` | Forged owner and metadata, escaped element names, duplicate IDs, copied secrets, unchanged upload, normal config save, copy, create; live job untouched after refusal |
| `WebhookIdentityTest` | `test` | Runs as owner, removed or disabled owner, owner lost while queued, no merging across identities |
| `WebhookDuplicateTest`, `WebhookRestartTest` | `test` | 100 copies in parallel and across restart; `STARTING` not repeated; pending callback survives |
| `WebhookRedactionTest` | `test` | Searches pages, API, logs and files for secrets, proofs and password values |
| `WebhookCallbackTest` | `test` | Approval, redirects, rebinding resolver, retries, proxy, one callback |
| `WebhookRedeliverTest`, `WebhookAlsoStartTest`, `WebhookCliTest`, `WebhookConversionTest`, `WebhookMetricsTest` | `test` | Remaining stories |
| Vitest `webhooks.test.js` | root | Page behaviour |

Loopback is always blocked, so callback tests replace the resolver and connector through package-private seams. No system property may disable the policy.

### Suggested order

1. Model, secret, gate, service, index and their tests. Nothing is reachable from outside yet.
2. Endpoint, store, duplicates, processing, identity, filters and mapping, basic pages: stories 1–4.
3. Also start, shared ownership, redelivery: stories 5–7.
4. Callback and signed URLs: stories 8–9.
5. CLI, administration, metrics, conversion, help: stories 10–11.

URL signature *verification* belongs in step 2: until it exists, any query string on a non-GitLab hook must be rejected.

## Project Structure

### Documentation (this feature)

```text
specs/001-inbound-webhook-triggers/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── inbound-http.md
│   ├── result-callback.md
│   └── management.md
├── checklists/requirements.md
└── tasks.md              # Created by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/
├── jenkins/triggers/webhook/          # New package
├── hudson/cli/                        # 4 new commands
└── hudson/model/                      # AbstractItem, ItemGroupMixIn, Job
core/src/main/resources/
├── jenkins/triggers/webhook/          # Jelly, help, Messages.properties
├── jenkins/job/OverviewTab/
└── hudson/model/{Job,BuildAuthorizationToken}/
core/src/test/java/jenkins/triggers/webhook/
test/src/test/java/jenkins/triggers/webhook/
src/main/js/pages/project/webhooks/    # New bundle
src/main/scss/pages/_webhooks.scss
src/test/js/webhooks.test.js
war/src/main/webapp/help/project-config/triggerRemotely*.html
```

**Structure Decision**: Follow the existing module layout. The package sits beside `jenkins.triggers.ReverseBuildTrigger`, and tests that need a running Jenkins go in the `test` module. Only English text is added; translations follow the project's usual process.

## Risks

| Risk | Handling |
|---|---|
| The Pipeline `properties` step may remove hooks | Unverified; test early in step 1 (R16) |
| Uploads of jobs are deserialised twice, which may surprise plugin converters | Detached object, `onLoad` never called on it; run the existing upload tests; ask for core maintainer review |
| Large bodies: 500 × 5 MB per hook in the worst case | Compression, configurable history, documented |
| Unauthenticated senders can make the controller read 5 MB per request | Buffers grow with data received; unknown hooks and wrong GitLab tokens are refused before the body is read |
| Synchronous disk writes on slow storage may miss the 200 ms goal | Two small fsynced files per delivery; measured in quickstart |
| Anyone who can change the job influences what runs as the owner | Accepted in the spec; the creator is told. Needs security review |

## Complexity Tracking

No constitution violations to justify.
