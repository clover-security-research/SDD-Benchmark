# Implementation Plan: Inbound Webhook Triggers

**Branch**: `001-inbound-webhook-triggers` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-inbound-webhook-triggers/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Give every Jenkins job a **Webhooks** page where job owners create up to 20 hooks. Each hook has
an unguessable URL (`/webhook/<id>/`), a secret shown once, a provider preset (GitHub, GitLab,
Bitbucket Cloud, Generic), event and ref filters, a payload-to-parameter mapping, an opt-in list
of URL parameters, an **Also start** list, an optional result callback, and exactly one owner on
whose authority it starts builds. Deliveries are authenticated, stored, answered with `202` and
processed in the background; a **Deliveries** tab shows what arrived and why it did or did not
build; deliveries can be redelivered; CLI, REST and administrator settings complete it.

Technical approach (details and reasons in [research.md](research.md)):

- New core package `jenkins.webhook`; no new runtime dependency.
- Each hook is kept twice: an authoritative **sealed record** under
  `$JENKINS_HOME/webhooks/<hookId>/`, written only by `WebhookManager`, and a portable copy in a
  `WebhookJobProperty` in the job's `config.xml`. Every decision (owner, permissions, targets,
  secret) reads the sealed record; XML imports are reconciled against it under the importing
  user's own permissions and are refused as a whole when they break a rule.
- Receiver: `UnprotectedRootAction` + `CrumbExclusion`; HMAC-SHA256 / token verification over the
  raw body with constant-time comparison; atomic claim of the delivery ID before recording.
- Builds are started with the same call as **Build Now**, after checking Item/Read and
  Item/Build for the hook's **owner** (and, for redeliveries, the redelivering user) per target
  at processing time. No code runs as the owner and no build-identity override is installed.
- Callbacks go only to administrator-approved destinations, redirects followed manually with the
  same check on every hop.

## Technical Context

**Language/Version**: Java 21 (built and tested on JDK 21 and 25); Jelly views; a small amount of JavaScript/SCSS in the existing webpack build

**Primary Dependencies**: Jenkins core's existing stack — Stapler (routing, Jelly, `@ExportedBean`), XStream via `XmlFile`, `hudson.util.Secret`, Spring Security (`Authentication`, ACLs), json-lib, args4j (CLI), `java.net.http.HttpClient` via `ProxyConfiguration`. No additions.

**Storage**: Files under `$JENKINS_HOME`: job `config.xml` (portable hook copy), `webhooks/<hookId>/` (sealed hook record, delivery metadata XML, raw bodies, rejected ring, dedup logs), `jenkins.webhook.WebhookGlobalConfiguration.xml`

**Testing**: JUnit 5; unit tests in `core/src/test/java`, `JenkinsRule` integration tests in `test/src/test/java` (`MockAuthorizationStrategy`, embedded HTTP server for callbacks, `CLICommandInvoker`); `mvn spotless:apply`, checkstyle, SpotBugs, `yarn lint`

**Target Platform**: Jenkins controller (WAR on the bundled Winstone/Jetty), any OS supported by Jenkins

**Project Type**: Feature inside an existing Java web application (Maven multi-module: `core`, `war`, `test`, `cli`)

**Performance Goals**: 99 % of deliveries acknowledged within 200 ms at 50 deliveries/s sustained (SC-002); median push-to-build-start under 5 s (SC-003)

**Constraints**: Body ≤ 5 MB; backlog ≤ 10,000; ≤ 20 hooks per job; ≤ 20 also-start jobs per hook; history 500 per hook by default; ≤ 50 rejected records per hook; duplicate IDs remembered ≥ 30 days; mapped values ≤ 4 KB; callback response excerpt ≤ 4 KB; no new runtime dependencies; no inline script (CSP); accepted deliveries and pending callbacks survive restarts

**Scale/Scope**: Controllers with thousands of jobs; roughly 35 new Java classes, 15 Jelly views, 4 CLI commands, 1 global configuration, 1 management page; small edits to 4 existing core files

No item is left as NEEDS CLARIFICATION; see research.md, "Open items carried forward", for
decisions that should be confirmed by a maintainer.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders only), so
it defines no principles and no gates. **Result: PASS — nothing to violate, before and after
design.** This is recorded as an open item rather than treated as approval; ratifying a
constitution is a separate step (`/speckit-constitution`).

In its absence the plan holds itself to the rules the repository and the specification already
state, and these were checked after Phase 1 design:

| Gate | Source | Status |
|---|---|---|
| Uses the repository's languages, frameworks, module layout and conventions | user request, `CONTRIBUTING.md` | PASS — `jenkins.webhook` in `core`, Jelly, `Messages.properties`, tests in `core`/`test` |
| No new runtime dependency in core | spec, Assumptions | PASS (research R2) |
| Every delivery authenticated; no build without valid proof of the secret | spec G2, FR-020, SC-004 | PASS (R6, R7) |
| A hook never starts a job its owner (and redeliverer) could not start with Build Now; no channel assigns ownership to someone else or widens a hook beyond the editor's own reach | spec G3, FR-010–FR-015, FR-045 | PASS (R3, R3a, R11, R12) |
| No secret or received credential retrievable after the one-time display | FR-004, FR-038, SC-007 | PASS (R5, R14) |
| Jenkins contacts only approved callback destinations | FR-034, SC-008 | PASS (R15) |
| Sender-supplied content displayed as inert text; sender IDs never determine storage paths | FR-024, FR-040 | PASS (R4, R14) |
| State-changing requests are POST with permission checks in the handler | FR-042, core conventions | PASS (R16) |
| New API surface marked `@Restricted(NoExternalUse.class)` / `@since TODO` unless deliberately public | core conventions | PASS — only `WebhookCause` getters are exported |

## Project Structure

### Documentation (this feature)

```text
specs/001-inbound-webhook-triggers/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── receiver.md      # POST /webhook/<id>/
│   ├── callback.md      # outbound result callback
│   ├── job-webhooks.md  # job pages, state-changing requests, REST reads, administration
│   ├── cli.md           # CLI commands
│   └── config-xml.md    # hooks in job configuration export/import/copy
├── checklists/          # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/webhook/
├── Webhook.java, ParameterMapping.java, AlsoStartEntry.java, WebhookPreset.java
├── WebhookJobProperty.java            # portable copy in config.xml; reconciliation entry point
├── SealedHook.java, HookHistoryEntry.java
├── WebhookStore.java                  # $JENKINS_HOME/webhooks/<id>/ files, id → record index
├── WebhookManager.java                # the only writer: create/edit/delete/enable/take ownership/
│                                      #   regenerate/convert/redeliver + all validation and permission checks
├── WebhookReconciler.java             # XML import/copy rules (research R3a), hidden-entry tokens
├── WebhookItemListener.java           # commit staged imports; delete/rename/copy/load handling
├── WebhookRootAction.java             # /webhook/<id>/ receiver + CrumbExclusion
├── SignatureVerifier.java             # per-preset proof of secret, constant-time
├── DedupIndex.java                    # atomic claim, 30-day day-files
├── Delivery.java, TargetRecord.java, CallbackOutcome.java, RejectedRecord.java
├── DeliveryStore.java                 # per-hook deliveries, open markers, retention, rejected ring
├── RequestRedactor.java               # header/query redaction before storage
├── WebhookDispatcher.java             # bounded backlog, worker pool, restart recovery
├── DeliveryProcessor.java             # event, filters, parameters, targets, owner checks, scheduling
├── PayloadDocument.java, PayloadPath.java, RefGlob.java
├── WebhookCause.java                  # build cause (display only)
├── BuildTracker.java                  # QueueListener + RunListener → completion of deliveries
├── CallbackDestinations.java, CallbackSender.java
├── WebhookGlobalConfiguration.java    # administrator settings, feature switch
├── WebhookStatistics.java, WebhookManagementLink.java
├── WebhookJobAction.java              # job/<name>/webhooks/ (+ TransientActionFactory)
├── WebhookPage.java, DeliveryPage.java  # per-request, per-viewer view/API models (@ExportedBean)
└── cli/ListWebhooksCommand.java, CreateWebhookCommand.java,
        DeleteWebhookCommand.java, RedeliverWebhookCommand.java

core/src/main/resources/jenkins/webhook/
├── Messages.properties
├── WebhookJobAction/{index,new,deliveries,created,convertBanner}.jelly (+ .properties)
├── WebhookPage/{index,configure,secret}.jelly, DeliveryPage/index.jelly
├── WebhookGlobalConfiguration/config.jelly, help-*.html
├── WebhookManagementLink/index.jelly
└── WebhookCause/description.jelly

Existing files edited:
├── core/src/main/java/hudson/model/AbstractItem.java                       # per-reader redaction hook in writeConfigDotXml (R12)
├── core/src/main/resources/hudson/model/Job/index.jelly                    # include Convert-to-webhook banner
├── core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly  # pointer to Webhooks
└── war/src/main/webapp/help/project-config/triggerRemotely.html           # pointer to Webhooks

src/main/js/pages/webhooks/ , src/main/scss/pages/_webhooks.scss           # only if behaviour beyond existing components is needed

core/src/test/java/jenkins/webhook/      # unit: SignatureVerifier, PayloadPath, RefGlob, RequestRedactor,
                                         #       CallbackDestinations, DedupIndex, PayloadDocument characterisation
test/src/test/java/jenkins/webhook/      # JenkinsRule: receiver, processing, ownership & permissions per channel,
                                         #       import/copy reconciliation, deliveries UI/API, redelivery, callbacks,
                                         #       CLI, global configuration, feature switch, restart recovery
```

**Structure Decision**: One new package `jenkins.webhook` in the `core` module, with resources
beside it and tests split between `core` (pure logic) and `test` (anything needing a running
controller), as the repository does for other core features. Existing classes are touched in
four places only (listed above); `hudson.model.Job`, `Queue`, `ParameterizedJobMixIn` and the security classes
are used, not changed.

## Design notes for task generation

Implementation order that keeps each user story independently testable:

1. **Foundation** — model classes, `WebhookStore`, `WebhookManager` (create/edit/delete,
   validation, audit), `WebhookJobProperty` mirror, `WebhookGlobalConfiguration`, feature switch.
2. **US1** — `WebhookRootAction`, `SignatureVerifier`, `DeliveryStore`, `WebhookDispatcher`,
   minimal `DeliveryProcessor` (owner check, start the hook's job), `WebhookCause`, hook
   list/add/hook pages, one-time secret view.
3. **US2** — `RequestRedactor`, Deliveries tab and detail page, rejected ring, restart
   persistence.
4. **US3** — event/ref filters, `PayloadDocument`/`PayloadPath`, parameter derivation, allowed
   URL parameters.
5. **US4** — `DedupIndex`.
6. **US5** — also-start, FR-015/FR-018, take ownership, `WebhookReconciler` and
   `WebhookItemListener` for import/copy/rename/delete, `config.xml` hidden entries.
7. **US6** — redelivery.
8. **US7** — `BuildTracker`, `CallbackDestinations`, `CallbackSender`.
9. **US8** — CLI commands, REST models, conversion banner, help texts, statistics page.

Security-critical behaviour that must have negative tests through every channel (UI form, REST,
CLI, `POST config.xml`, `createItem` with XML, copy): FR-013, FR-015, FR-018, FR-044, FR-045,
SC-004, SC-007, SC-008. The reconciliation in step 6 must be in place before the feature is
considered shippable, even though earlier stories are demonstrable without it: until then a
hook's portable copy in `config.xml` is ignored on import (sealed record wins), which is safe.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations (the constitution defines no gates). The following design elements
are more complex than the simplest possible solution and are justified here for reviewers:

| Element | Why Needed | Simpler Alternative Rejected Because |
|---------|------------|-------------------------------------|
| Hook kept twice (sealed record + copy in `config.xml`) | FR-008 requires hooks in job configuration; FR-007, FR-011–FR-015 require that a `config.xml` writer cannot set the owner, rewrite history or bypass the also-start check | `config.xml` alone: `updateByXml` applies the XML before anything can validate or refuse it. Sealed record alone: hooks would not be exported/imported |
| Manual redirect handling for callbacks | FR-034 applies the approved list to every hop | `HttpClient.Redirect.NORMAL` follows redirects to destinations nobody approved |
| Own worker pool and separate callback executor | FR-048 (configurable workers), FR-053 (a stuck delivery or slow destination must not block others) | Shared `Timer` pool: not sized by the setting and shared with unrelated core work |
| Per-reader redaction of also-start names in `config.xml` (edit to `AbstractItem`) | FR-018 | Existing `ExtendedReadRedaction` is skipped for readers with Item/Configure, who are exactly the teammates FR-018 is about |
