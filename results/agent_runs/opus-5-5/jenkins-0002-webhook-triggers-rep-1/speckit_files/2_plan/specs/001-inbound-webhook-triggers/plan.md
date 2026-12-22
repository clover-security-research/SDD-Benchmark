# Implementation Plan: Inbound Webhook Triggers

**Branch**: `001-inbound-webhook-triggers` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-inbound-webhook-triggers/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Give every Jenkins job up to 20 **hooks**: per-hook URL (`/webhook/<random id>/`) and secret, provider presets
(GitHub, GitLab, Bitbucket Cloud, Generic), event and ref filtering, payload-path → parameter mapping, an
**also start** job list, durable delivery history with redeliver, and a result callback to the sender.

Technical approach (details in [research.md](./research.md)): implemented in Jenkins core as a new package
`jenkins.webhooks`. Hooks are a `JobProperty` stored in the job's `config.xml` (so every config round-trip tool
works) with `Secret`-encrypted secrets and a server-side HMAC **seal** that lets Jenkins detect hooks added or
changed by XML submissions and re-assign ownership to the submitter (G3). An `UnprotectedRootAction` + scoped
`CrumbExclusion` receives deliveries, authenticates against the raw bytes in constant time, performs an atomic
per-hook duplicate check (delivery ID **and** signed-content fingerprint, G6), writes a `received` record, answers
`202`, and hands off to a bounded dispatcher (`503` when full). Workers filter, map and schedule builds as the hook
owner via a core `QueueItemAuthenticatorProvider`, so builds carry the owner's identity exactly as **Build Now**
would. Delivery records live under the job directory as one `XmlFile` per delivery (+ gzipped body), pruned to
the configured history size. A `RunListener`/`QueueListener`-driven tracker sends one callback per delivery through
`ProxyConfiguration`'s `HttpClient` with prefix allow-listing, an SSRF destination policy and retries. UI is Jelly
(`Webhooks` and `Deliveries` job actions), plus four CLI commands, Stapler REST export, a `GlobalConfiguration`
for admin settings, a "Convert to webhook" banner, and admin-only metrics.

## Technical Context

**Language/Version**: Java 21 (CI also builds on Java 25, per `Jenkinsfile` `jdks: [21, 25]`); Jelly views;
no new JavaScript beyond existing Design Library components.

**Primary Dependencies**: Existing core only — Stapler (`StaplerRequest2`, `@RequirePOST`, `@ExportedBean`),
XStream (`Items.XSTREAM2`, `XmlFile`), Spring Security (`ACL`, `Item.BUILD`, `QueueItemAuthenticatorProvider`),
json-lib (`net.sf.json`), commons-io (`BoundedInputStream`), JDK `javax.crypto.Mac`, `java.net.http.HttpClient`
via `hudson.ProxyConfiguration`, args4j (CLI). No new runtime dependencies (spec assumption).

**Storage**: `$JENKINS_HOME/jobs/<job>/config.xml` (hooks inside `WebhooksJobProperty`);
`<job root>/webhooks/<hookId>/{state.xml, deliveries/<seq>.xml, deliveries/<seq>.body.gz, rejected/<seq>.xml,
callbacks/<seq>.xml}`; `$JENKINS_HOME/jenkins.webhooks.WebhookGlobalConfiguration.xml`; seal key via
`HMACConfidentialKey` in `$JENKINS_HOME/secrets/`.

**Testing**: JUnit 5 + `@WithJenkins`/`JenkinsRule`, `MockAuthorizationStrategy`, `JenkinsSessionExtension`
(restart), JDK `HttpServer` callback receiver, in `test/src/test/java/jenkins/webhooks/`; plain unit tests in
`core/src/test/java/jenkins/webhooks/`. Spotless, SpotBugs, access-modifier checks as in CI.

**Target Platform**: Jenkins controller (Linux/Windows/macOS JVM, servlet container via Winstone/Jetty).

**Project Type**: Web application / server (Jenkins core module `core`, integration tests module `test`,
help in `war`).

**Performance Goals**: p99 acknowledgement < 200 ms at 50 deliveries/s (SC-002); median provider-push-to-build-
start < 5 s (SC-003); O(1) hook lookup and duplicate check.

**Constraints**: Body ≤ 5 MB; pending queue ≤ 10,000; ≤ 20 hooks/job; ≤ 50 also-start jobs/hook; mapped values
≤ 4 KB; callback response excerpt ≤ 4 KB; default history 500 (rejected 100) per hook; constant-time secret
comparison; FIPS-compatible crypto (HMAC-SHA256, SHA-256); CSP-compatible views (no inline script); all delivery
content rendered as inert text.

**Scale/Scope**: Controllers with ~1,400 jobs (Kestrel); up to 20 × 500 delivery records per job; 10 user stories,
49 functional requirements; ~40 new Java classes, ~20 Jelly views, 4 CLI commands.

No item remains NEEDS CLARIFICATION; all decisions are recorded in [research.md](./research.md) (R1–R23).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template (placeholders only), so it defines no enforceable
principles. In its place, the gates below are the repository's own conventions (`CONTRIBUTING.md`, existing core
patterns) and the spec's goals G1–G6. Decision recorded: treat these as the governing gates for this feature.

| Gate | Pre-research | Post-design | Evidence |
|---|---|---|---|
| Use existing languages/frameworks/structure (Java core, Jelly, Stapler, XStream) | PASS | PASS | R1, R2, R17; Project Structure below |
| No new runtime dependencies | PASS | PASS | R14 (own path evaluator), R20 (own metrics), JDK HttpClient |
| Security model: Item/Read, Item/Configure, Item/Build, Overall/Administer respected; G3 never weakened | PASS | PASS | R10, R11; [contracts/rest-api.md](./contracts/rest-api.md), [contracts/job-config-xml.md](./contracts/job-config-xml.md) |
| CSRF: state-changing UI/REST routes require crumb; only `/webhook/` excluded | PASS | PASS | R4, R22 |
| Secrets encrypted at rest and never exported | PASS | PASS | R3; data-model "Never exported" |
| Backward compatibility: "Trigger builds remotely" untouched; jobs without hooks keep identical `config.xml` | PASS | PASS | R18; data-model §1 |
| Tests accompany every behavior (JenkinsRule integration + unit) | PASS | PASS | R23; [quickstart.md](./quickstart.md) test map |
| Localization via `Messages.properties`; accessibility via Design Library components | PASS | PASS | R17 |
| Feature switch hides everything without data loss | PASS | PASS | R19 |

No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-inbound-webhook-triggers/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── delivery-endpoint.md
│   ├── callback.md
│   ├── rest-api.md
│   ├── cli-commands.md
│   └── job-config-xml.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/webhooks/
├── WebhookFeature.java                    # jenkins.webhooks.enabled switch (FR-046)
├── WebhookGlobalConfiguration.java        # admin settings, @Symbol("webhooks") (FR-045)
├── WebhooksJobProperty.java               # hooks in config.xml, submission/seal rules (FR-043)
├── Hook.java                              # hook model + applyEdit/ownership rules (FR-003..FR-010)
├── HookPreset.java                        # GitHub/GitLab/Bitbucket Cloud/Generic strategies (FR-012, FR-015..FR-020)
├── ParameterMapping.java
├── HookHistoryEntry.java
├── HookSeal.java                          # HMACConfidentialKey-based seal (R11)
├── HookRegistry.java                      # hookId → job index; ItemListener (R5, R12)
├── WebhookRootAction.java                 # POST /webhook/<id>/ (UnprotectedRootAction)
├── WebhookCrumbExclusion.java
├── DeliveryAuthenticator.java             # signature/token verification, constant time (R6)
├── Delivery.java, DeliveryOutcome.java, JobStart.java, CallbackRecord.java, MappedValue.java
├── DeliveryLog.java                       # per-hook storage, index, atomic duplicate check, pruning (R7, R8)
├── DeliveryDispatcher.java                # bounded executor, interrupted-at-startup (R9)
├── DeliveryProcessor.java                 # parse, filter, map, schedule (FR-019..FR-028)
├── PayloadPath.java                       # $ .name [n] ['name'] evaluator (R14)
├── RefGlob.java                           # glob → regex (R13)
├── WebhookCause.java                      # + description.jelly link (FR-028)
├── WebhookAuthorizationAction.java
├── WebhookQueueItemAuthenticatorProvider.java   # builds run as owner/redeliverer (R10)
├── CallbackTracker.java                   # RunListener/QueueListener, restart reconcile (R16)
├── CallbackSender.java                    # HttpClient, retries, redirects (R16)
├── CallbackDestinationPolicy.java         # scheme/address checks, prefix matching (FR-030, FR-032)
├── WebhooksAction.java, HookPage.java     # /job/x/webhooks/... UI + REST (FR-001, FR-004..FR-010)
├── DeliveriesAction.java, DeliveryPage.java   # /job/x/deliveries/... UI + REST + redeliver (FR-034..FR-038)
├── WebhooksActionFactory.java             # TransientActionFactory<Job>
├── RemoteTriggerConversion.java           # Convert to webhook (FR-047)
├── WebhookMetrics.java, WebhookAdminLink.java   # FR-049
└── cli/
    ├── ListWebhooksCommand.java
    ├── CreateWebhookCommand.java
    ├── DeleteWebhookCommand.java
    └── RedeliverWebhookCommand.java

core/src/main/resources/jenkins/webhooks/
├── Messages.properties
├── WebhookGlobalConfiguration/config.jelly (+ help-*.html)
├── WebhooksAction/{index.jelly, new.jelly, secret.jelly, conversionBanner.jelly}
├── HookPage/{index.jelly, configure.jelly, help-*.html}
├── DeliveriesAction/index.jelly
├── DeliveryPage/index.jelly
├── WebhookCause/description.jelly
└── WebhookAdminLink/index.jelly

core/src/main/resources/hudson/model/Job/index.jelly                       # optional include of conversion banner (R18)
core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly  # point to Webhooks (FR-048)
war/src/main/webapp/help/project-config/triggerRemotely.html               # point to Webhooks (FR-048)

core/src/test/java/jenkins/webhooks/
├── PayloadPathTest.java, RefGlobTest.java, DeliveryAuthenticatorTest.java
├── CallbackDestinationPolicyTest.java, HookSealTest.java, HookPresetTest.java

test/src/test/java/jenkins/webhooks/
├── WebhookEndpointTest.java, FilterAndMappingTest.java, DeliveriesTabTest.java, DuplicateDeliveryTest.java
├── AlsoStartTest.java, HookOwnershipTest.java, GenericQueryAndCallbackTest.java, RedeliverTest.java
├── WebhookCliTest.java, WebhookRestApiTest.java, WebhookConfigRoundTripTest.java, ConvertRemoteTriggerTest.java
├── WebhookRestartTest.java, WebhookFeatureSwitchTest.java, WebhookJobLifecycleTest.java
└── WebhookLoadSmokeTest.java (disabled by default)
```

**Structure Decision**: Single Jenkins core feature. Production code in the existing `core` Maven module under the
new package `jenkins.webhooks` (Java) and the matching resource directory (Jelly, help, `Messages.properties`);
integration tests in the existing `test` module; pure unit tests in `core/src/test`; help text in `war`.
No new Maven modules.

## Key Design Points

1. **Request path** (FR-011–FR-018): lookup → size → authenticate → enabled → duplicate (atomic, per-hook lock) →
   persist `received` → enqueue → `202`. See [contracts/delivery-endpoint.md](./contracts/delivery-endpoint.md).
2. **Identity** (FR-005, FR-026, FR-027, FR-037): permission checks with the owner's (or redeliverer's)
   `Authentication`; builds carry `WebhookAuthorizationAction` consumed by
   `WebhookQueueItemAuthenticatorProvider`.
3. **Ownership** (FR-007, FR-008, FR-043): UI/CLI edits through `Hook.applyEdit`; XML submissions through the
   seal check in `WebhooksJobProperty` (research R11). The deviation from "refuse" for the hook's *own* job in an
   XML submission (saved disabled instead, because `updateByXml` cannot roll back after unmarshalling) is the
   only place where refusal is replaced by a safe equivalent; it never lets a build start with more rights.
4. **Durability** (FR-039, FR-040): synchronous small writes for `received`; `interrupted` on startup;
   callback state in `callbacks/` reconciled at startup.
5. **Redaction and inert rendering** (FR-035, FR-036): redaction happens before anything is written to disk;
   views rely on Jelly escaping; raw body only as `text/plain` attachment with `nosniff`.
6. **SSRF** (FR-030–FR-032): prefix allow-list + destination policy on every hop; residual DNS-rebinding risk
   documented in research R16.

## Risks and Mitigations

| Risk | Mitigation |
|---|---|
| URL name `webhook` collides with a plugin's root action | Well-known provider plugins use other names (`github-webhook`, `generic-webhook-trigger`, `bitbucket-hook`); check the update-center plugin list for `getUrlName() == "webhook"` during implementation and call any collision out in the changelog. |
| Queue folding merges two webhook-triggered items | `WebhookAuthorizationAction.shouldSchedule` and distinct `ParametersAction`; tracker follows `Queue.Item.getFuture()` so both deliveries still get callbacks. |
| Large history disk usage | gzip bodies, configurable caps, rejected history without bodies. |
| Pipeline Graph View doesn't render the cause | Owned by Pipeline UX team (spec assumption); classic cause rendering works. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| — | — | — |
