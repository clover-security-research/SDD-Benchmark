# Implementation Plan: Inbound Webhook Triggers

**Branch**: `001-inbound-webhook-triggers` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-inbound-webhook-triggers/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Every buildable job gets a **Webhooks** tab. From it, Item/Configure users create up to 20 hooks per job. Each hook has a random URL (`/webhook/<hookId>/`), a secret that is shown once, a provider preset (GitHub, GitLab, Bitbucket Cloud, Generic), event and ref filters, payload-to-parameter mapping, an allow-list of URL parameters, optional fan-out to other jobs, and a result callback restricted to allowed URL prefixes.

The technical approach is entirely inside Jenkins core (`core/`, package `jenkins.webhooks`):

- Hooks live in a hidden `WebhooksJobProperty` in `config.xml`, so they round-trip through XML, the CLI, Job DSL and JCasC.
- An `UnprotectedRootAction` verifies the HMAC or token in constant time, claims the delivery ID atomically, persists a redacted record under the job directory, and answers `202` before a bounded worker pool filters, maps and schedules builds.
- Builds run as the hook owner (or the redelivering user) through a core `QueueItemAuthenticatorProvider`. Permissions are re-checked at delivery time.
- A run listener and a queue listener drive exactly-once callbacks through Jenkins' proxy settings, with per-hop redirect allow-listing and a restart-safe journal.
- Ownership rules (edit ⇒ editor becomes owner; XML-submitted owner not trusted; copies regenerated and disabled) are enforced through every save path, including `updateByXml`. A small rollback hardening in `AbstractItem.updateByXml` supports this.

Details: [research.md](./research.md).

## Technical Context

**Language/Version**: Java 21 (CI also runs JDK 25); Jelly views; JavaScript (ES modules, webpack) and SCSS for any client behaviour

**Primary Dependencies**: Existing core dependencies only. These are Stapler (routing, `@POST`, `@RequirePOST`, export API), XStream (`XmlFile`, `Items.XSTREAM2`), json-lib (`net.sf.json`), Spring Security (via `ACL`, `QueueItemAuthenticator`), args4j (CLI), Apache Ant `SelectorUtils` (glob), `java.net.http.HttpClient` via `ProxyConfiguration`, and `javax.crypto.Mac`. No new libraries.

**Storage**:
- Hook configuration: the job's `config.xml` (XStream; secret as `hudson.util.Secret`).
- Deliveries: `<job rootDir>/webhooks/<hookId>/deliveries/<seq>.xml` + `<seq>.body`, plus `rejected.xml`.
- Callback journal: `$JENKINS_HOME/webhooks/pending.xml`.
- Settings: `GlobalConfiguration` XML.

**Testing**:
- JUnit 5 + Mockito for unit tests in `core/src/test/java/jenkins/webhooks/`.
- `@WithJenkins` (`JenkinsRule`), `JenkinsSessionExtension` / `RealJenkinsExtension` for restart tests, and HtmlUnit `WebClient` for UI tests in `test/src/test/java/jenkins/webhooks/`.
- Vitest for any new JS (`src/main/js`).
- Spotless, SpotBugs and ESLint as in CI.

**Target Platform**: Jenkins controller (Linux/Windows/macOS JVM, servlet container: Winstone/Jetty 12)

**Project Type**: Web application, delivered as a feature of an existing server-side monolith (Jenkins core: `core` + `war` + `test` modules)

**Performance Goals**: Acknowledgement p99 < 200 ms at 50 deliveries/s, independent of queue load (SC-002). Push → build start median < 5 s (SC-003). Backlog capacity 10,000 deliveries.

**Constraints**:
- Body ≤ 5 MB; mapped value ≤ 4 KB; 20 hooks/job; 50 additional jobs; history 500/hook (configurable); rejected allowance 100/hook; callback timeout 10 s, 3 retries.
- Constant-time secret comparison.
- No secrets on disk in plain text, in records, or in any output.
- No new third-party dependency.
- The feature must be hideable with `-Djenkins.webhooks.enabled=false` without losing configuration.

**Scale/Scope**: Controllers with thousands of jobs and up to 20 hooks each (lazy per-hook delivery loading, O(1) hook routing). About 40 new Java classes, about 25 Jelly views and properties files, 4 CLI commands, 3 small edits to existing core classes (`Job.doConfigSubmit`, `AbstractItem.updateByXml`, remote-trigger help text and banner), about 14 JenkinsRule test classes.

All items resolved; see [research.md](./research.md) R1–R17. No `NEEDS CLARIFICATION` remains.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the **unfilled template**: every principle is a placeholder (`[PRINCIPLE_1_NAME]`, …) and no version is ratified. No project-specific gates can be violated. Nobody was available to ratify a constitution, and the constitution is out of scope for this step. In its place, the plan is gated on the repository's own documented conventions (`CONTRIBUTING.md`, CI in `Jenkinsfile`) and on the spec's goals:

| Gate (source) | Pre-design | Post-design |
|---|---|---|
| Use existing languages, frameworks and structure (user input, CONTRIBUTING) | PASS: Java/Jelly in `core`, tests in `core`/`test` | PASS: see Project Structure; no new module |
| No new third-party dependency (spec assumption) | PASS | PASS: R10, R12, R15 use only existing deps |
| Security goals G2/G3 hold on every path (spec) | PASS: design intent | PASS: R4 (all save paths), R5 (run-as, fail closed), R6 (constant time), R12 (callback allowlist per hop), R13 (redaction at write) |
| Tests accompany behaviour (CONTRIBUTING: PRs need tests; CI runs them) | PASS | PASS: test matrix in quickstart.md, one suite per user story |
| Formatting and static analysis (Spotless, SpotBugs, ESLint in CI) | PASS | PASS: quickstart §1 |
| Compatibility: no breaking change to existing APIs and behaviour; the remote-trigger token keeps working (FR-047) | PASS | PASS: the edits to `Job`/`AbstractItem` are behaviour-preserving for existing data. New public types are `@Restricted(NoExternalUse)` unless they are extension points |
| Localization (Jenkins uses `Messages.properties`) | PASS | PASS: all strings through `Messages` / Jelly `%` keys |

**Result**: no violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-inbound-webhook-triggers/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── webhook-endpoint.md
│   ├── result-callback.md
│   ├── rest-api.md
│   └── cli.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/webhooks/
├── WebhooksJobProperty.java          # hooks container in config.xml; XML reconciliation (R3, R4)
├── WebhooksDescriptorVisibilityFilter.java
├── Webhook.java                      # hook entity (+ Stapler web methods for hook page)
├── ParameterMapping.java
├── HookHistoryEntry.java
├── WebhookPreset.java                # signature/event/ref/delivery-ID rules + defaults
├── WebhookRegistry.java              # hookId → trusted state; routing; ItemListener
├── WebhookOwnership.java             # FR-010/011/012 rules shared by UI, CLI, XML
├── WebhookConfigurationException.java
├── endpoint/
│   ├── WebhookEndpoint.java          # UnprotectedRootAction "webhook"
│   ├── HookReceiver.java             # POST handling, response codes
│   ├── WebhookCrumbExclusion.java
│   ├── SignatureVerifier.java
│   ├── BoundedBody.java              # 5 MB limit
│   └── DeliveryRedactor.java
├── delivery/
│   ├── DeliveryRecord.java (+ HeaderEntry, QueryEntry, ParameterResolution,
│   │   TargetJobResult, CallbackState, CallbackAttempt, DeliveryOutcome)
│   ├── RejectedRequestRecord.java
│   ├── DeliveryLog.java              # per-hook index, atomic claim, prune, interrupted
│   ├── DeliveryStore.java            # files under job dir
│   ├── WebhookDispatcher.java        # bounded ThreadPoolExecutor
│   ├── DeliveryProcessor.java        # filter, map, permission re-check, schedule
│   ├── JsonPath.java
│   ├── PayloadParser.java            # JSON / form payload, depth guard
│   └── Redeliverer.java
├── build/
│   ├── WebhookCause.java
│   ├── WebhookTriggerAction.java     # InvisibleAction + FoldableAction
│   ├── WebhookQueueItemAuthenticator.java
│   ├── WebhookQueueItemAuthenticatorProvider.java
│   ├── WebhookRunListener.java
│   └── WebhookQueueListener.java
├── callback/
│   ├── CallbackSender.java           # proxy-aware client, retries, redirect allowlist
│   ├── CallbackDestinations.java     # FR-030 resolution
│   ├── PendingDeliveries.java        # $JENKINS_HOME/webhooks/pending.xml
│   └── PendingDeliveryRecovery.java  # @Initializer
├── ui/
│   ├── WebhooksTab.java              # jenkins.model.Tab, url "webhooks"
│   ├── WebhooksTabFactory.java       # TransientActionFactory<Job>
│   ├── DeliveriesView.java
│   ├── RemoteTriggerConversionAction.java  # banner + convert
│   └── WebhooksManagementLink.java   # metrics page /manage/webhooks
├── cli/
│   ├── ListWebhooksCommand.java
│   ├── CreateWebhookCommand.java
│   ├── DeleteWebhookCommand.java
│   └── RedeliverWebhookCommand.java
├── WebhookGlobalConfiguration.java
├── WebhookMetrics.java
├── WebhooksFeature.java              # ENABLED flag
└── WebhooksExtensionFilter.java

core/src/main/resources/jenkins/webhooks/
├── Messages.properties
├── WebhookGlobalConfiguration/config.jelly (+ help-*.html)
├── build/WebhookCause/description.jelly
├── ui/WebhooksTab/{index,deliveries,newHook}.jelly
├── Webhook/{index,configure,secret}.jelly
├── delivery/DeliveryRecord/index.jelly
├── ui/RemoteTriggerConversionAction/jobMain.jelly
└── ui/WebhooksManagementLink/index.jelly

core/src/main/java/hudson/model/Job.java                 # keep hidden reconfigurable properties when form has no "properties"
core/src/main/java/hudson/model/AbstractItem.java        # updateByXml rollback on onLoad failure
core/src/main/resources/hudson/model/BuildAuthorizationToken/  # help text points to Webhooks (FR-048)
core/src/main/resources/images/symbols/webhook.svg       # tab icon (optional; fallback symbol-link)
src/main/js/pages/webhooks/                             # small helpers: mapping row add/remove, copy-once (only if Jelly + existing behaviours are insufficient)

core/src/test/java/jenkins/webhooks/                     # unit: SignatureVerifierTest, JsonPathTest, DeliveryRedactorTest,
                                                         #   WebhookPresetTest, DeliveryIdTest, CallbackDestinationsTest, DeliveryLogTest
test/src/test/java/jenkins/webhooks/                     # JenkinsRule suites listed in quickstart.md §1
```

**Structure Decision**: Single existing project (Jenkins core multi-module build). All production code goes in the `core` module under the new package `jenkins.webhooks`, following the convention that new core features live in `jenkins.*`. Views go under `core/src/main/resources` with the same package path. Integration tests go in the `test` module, unit tests in `core/src/test`, and front-end code (if any) in `src/main/js` built by the existing webpack config. Existing classes are touched only where noted above.

## Phase 0 & Phase 1 outputs

- [research.md](./research.md): R1–R17, all decisions with rationale and alternatives.
- [data-model.md](./data-model.md): entities, validation, the outcome state machine, relationships.
- [contracts/webhook-endpoint.md](./contracts/webhook-endpoint.md): inbound HTTP contract.
- [contracts/result-callback.md](./contracts/result-callback.md): outbound callback contract.
- [contracts/rest-api.md](./contracts/rest-api.md): UI routes, REST JSON, config.xml shape.
- [contracts/cli.md](./contracts/cli.md): CLI commands.
- [quickstart.md](./quickstart.md): validation guide.

## Key risks and mitigations

| Risk | Mitigation |
|---|---|
| Hooks silently dropped when the job Configure form is submitted (`DescribableList.rebuild` / `t.clear()`) | `reconfigure` returns `this`; the `Job.doConfigSubmit` null-properties branch is fixed; the `WebhookConfigXmlRoundTripTest` covers Configure-form saves |
| Owner spoofing or ID cloning via XML, copy or reload | R4 reconciliation in `setOwner` while `currentlyUpdatingByXml`; registry trusted state; `onCopied` safety net; `updateByXml` rollback |
| Webhook builds running with more authority than the owner | Core `QueueItemAuthenticatorProvider` with high ordinal; fails closed to anonymous; permission re-check at delivery time |
| SSRF through callbacks | Prefix allowlist with mandatory host; per-hop redirect check; no userinfo; responses capped at 4 KB |
| History flooding / disk exhaustion | Rejected requests stored minimally in a separate 100-entry ring; body size cap; pruning |
| Interaction with Authorize Project plugin | Our provider only answers for items carrying `WebhookTriggerAction`; all others fall through unchanged |
| `/webhook/` URL already used by a plugin | No known widely used plugin binds `/webhook/` (GitHub uses `/github-webhook/`, Generic Webhook Trigger `/generic-webhook-trigger/`); verify during implementation against the update center and document |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Nothing to justify.
