# Implementation Plan: Inbound Webhook Triggers

**Branch**: `001-webhook-triggers` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-webhook-triggers/spec.md`

## Summary

Add built-in, job-scoped webhook configuration and durable delivery processing to Jenkins core. Store hook configuration as a persisted `OptionalJobProperty` on each `Job`; expose an item-scoped management/history action, a public ingress route guarded by provider-specific credentials, and `CLICommand` operations. Persist a delivery before acknowledging it, then dispatch it asynchronously, deduplicate on `(hook ID, provider delivery ID)`, and schedule each target using Jenkins' queue under the stored hook owner's identity. Track correlated builds with a `RunListener`; after all started builds finish, send the aggregate result through Jenkins' proxy-aware HTTP client and persist callback outcome. Keep delivery history in a separate bounded store under the job root directory so request volume does not rewrite job configuration.

## Technical Context

**Language/Version**: Java 21, matching this Jenkins core line's runtime baseline.

**Primary Dependencies**: Existing Jenkins core APIs: Stapler actions, `JobProperty` / `GlobalConfiguration`, `hudson.util.Secret`, Jenkins queue and ACL APIs, `CLICommand`, XStream persistence, and `ProxyConfiguration`; no new runtime dependency planned.

**Storage**: Hook settings and audit events in the job's normal `config.xml` through `JobProperty`; delivery records and compact deduplication index in a separate per-job directory beneath the job root; global enablement, worker capacity, history limit, callback timeout and dynamic callback host allowlist in a core `GlobalConfiguration`.

**Testing**: Core module JUnit Jupiter and Jenkins test harness, following `core/src/test/java`; cover model/persistence, provider verification, request limits, idempotency, permissions/queue authentication, CLI and Stapler flows, callbacks and restart recovery.

**Target Platform**: Jenkins controller running the supported JVM and servlet container; deliveries enter through the controller's HTTP endpoint.

**Project Type**: Java/Maven multi-module web application; implementation is in the `core` module.

**Performance Goals**: At 50 deliveries per second per controller, at least 99% of accepted requests receive an acknowledgment within 200 ms; normal-load median receipt-to-build-start below 5 seconds.

**Constraints**: Request body maximum 5 MiB; at most 20 hooks per job; mapped value maximum 4 KiB each; 500 delivery records per hook by default; callback timeout 10 seconds with up to three retries; asynchronous dispatch; secrets and signatures masked in user-facing and programmatic delivery details; builds retain normal `Item.BUILD` authorization.

**Scale/Scope**: All buildable Jenkins job types supported by `Job`/`ParameterizedJob`; four presets (GitHub, GitLab, Bitbucket Cloud, Generic); controller-wide ingress, bounded processing, and per-hook history.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only template placeholders and no ratified project principles or constraints. No constitution gate can be evaluated from it; use Jenkins core's existing Java/Maven, Stapler, persistence, ACL, and test-harness conventions as the project constraints. **Pre-research gate: pass; no stated constitution violation.**

## Project Structure

### Documentation (this feature)

```text
specs/001-webhook-triggers/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── webhook-api.md
```

`tasks.md` is left for the separate Spec Kit tasks step.

### Source Code (repository root)

```text
core/src/main/java/jenkins/webhook/
├── WebhookJobProperty.java          # Per-job settings and audit history
├── WebhookAction.java               # Job configuration, listing and details UI/API
├── WebhookRootAction.java           # Public ingress route, credential verification
├── WebhookCrumbExclusion.java        # Exempts only the authenticated provider POST route
├── WebhookService.java              # Admission, deduplication and async processing
├── DeliveryStore.java               # Durable per-job delivery records and pruning
├── WebhookConfiguration.java        # Controller-wide settings
├── WebhookCliCommand.java           # CLI operations (split by command as needed)
├── WebhookRunListener.java          # Build completion aggregation and callback dispatch
├── Provider.java                    # Provider event/ref/signature extraction
├── PayloadSelector.java             # Bounded selector grammar and mapping
└── ...

core/src/main/resources/jenkins/webhook/
├── WebhookAction/*.jelly            # Job screens and forms
├── WebhookJobProperty/*.jelly       # Job configuration fragment
└── ...

war/src/main/webapp/help/project-config/triggerRemotely.html
                                     # Point legacy guidance to the Webhooks feature

core/src/test/java/jenkins/webhook/
└── ...                               # Unit and Jenkins harness integration tests
```

**Structure Decision**: Implement the feature in `core` because it must apply to built-in job types without a provider plugin. Use a persisted optional `JobProperty` for job settings, a `RootAction` only for the public ingress address, per-job `Action` routes for permission-scoped UI/programmatic operations, core CLI extensions, and a `RunListener` for completion aggregation. Keep static web bundles out of `war`; server-rendered Jenkins job configuration and action pages follow existing core conventions.

## Design Decisions

- Use cryptographically random opaque hook identifiers and a controller-side registry mapping them to job/property data; rebuild/update the registry as jobs load or change. The ingress URL is `/webhook/{hookId}` and does not reveal the job full name.
- Authenticate against the exact received body bytes before parsing or scheduling. Use constant-time comparisons for token/digest checks, enforce the 5 MiB limit while reading, accept JSON and GitHub form-encoded `payload`, and reject unsupported/malformed formats without triggering a build.
- Check provider proof even for disabled hooks; only a validly authenticated request receives the acknowledged-disabled outcome.
- Register a narrowly scoped `CrumbExclusion` for the provider ingress path only; do not exempt job UI/API mutations from Jenkins CSRF protection.
- Persist the accepted delivery record and deduplication key before returning `202`; dispatch from a bounded controller worker pool and recover persisted pending records after restart. Preserve compact deduplication tombstones when old visible history is pruned so a previously seen provider ID can never trigger a second build. If admission capacity is exhausted, record an overload outcome and return `503` with `Retry-After`; do not acknowledge work that was not durably admitted.
- Use provider-specific event, ref, delivery-ID and signature extraction from the spec. The Generic preset defaults event to `trigger` and ref to `$.ref`; the initial selector grammar supports root, dot properties, quoted property names and numeric array indexes without adding a JSONPath dependency.
- Store hook owner as a Jenkins user ID. Resolve the owner and re-check `Item.BUILD` for every target at scheduling time; attach correlation/owner metadata for queue authentication. Missing or unresolvable owners and unauthorized targets fail closed and are recorded. Editing filters does not alter ownership unless the explicit take-ownership operation is used.
- Filter mapped inputs against each target's declared parameter definitions. Body mappings are applied first, query parameters override matching names, values are bounded to 4 KiB, and unknown target parameters are omitted.
- Link queued/running builds to delivery records through a dedicated cause/action. A `RunListener` records final outcomes, and callback dispatch begins when all accepted target builds are terminal (or immediately if none could be queued). Aggregate result is the worst completed Jenkins `Result`; no completed builds yields `NOT_BUILT`.
- Use `ProxyConfiguration`'s HTTP client builder for callback requests, with redirects enabled, 10-second timeout, and three retries with backoff for connection/server failures. Store only bounded response text (4 KiB), status, latency and final outcome.
- Treat callback overrides as untrusted because query strings are outside provider body signatures. Select query override before mapped override before hook default, require HTTP(S) without URL userinfo, allow only the configured callback origin or administrator-allowlisted hosts for dynamic destinations, and revalidate every redirect target against that policy.
- Redelivery is a read-permission-authorized POST over a previously authenticated persisted request. It copies the stored body/query/headers needed for processing, assigns a new `deliveryId` and `recordId` linked to the original record, skips only the sender signature check, then reapplies current filters and mappings.
- Provide secret-free list/detail views and CLI/API projections; persist credentials as Jenkins `Secret`. Job configuration export retains encrypted `Secret` values for round-trip. Explicit regenerate/create responses reveal the new secret once.
- Add an authorized legacy-conversion action that creates a Generic hook using the existing remote-trigger token as its secret while leaving the legacy trigger configured and functional.
- Show a ready-to-use Generic JSON/cURL example in the hook page, with the hook URL and ID filled in and the secret referenced through a local environment variable; do not add a sample-send action.
- Update the existing remote-trigger help and API guidance to point to the Webhooks feature while retaining instructions for the still-supported legacy trigger.
- Expose history and redelivery from the job action with `Item.READ`; hook management and secret rotation require `Item.CONFIGURE`. Register controller-wide controls in a `GlobalConfiguration`. Provide CLI operations through Jenkins `CLICommand` extensions and keep the same item permission checks as the UI.

## Constitution Check (post-design)

No ratified constitution rules are present. The design follows repository conventions and adds no runtime library or module. Security and persistence requirements are addressed through Jenkins' ACL/queue authentication, encrypted `Secret`, normal queue scheduling, durable records and permission-scoped actions. **Post-design gate: pass; no unresolved gate violation.**

## Complexity Tracking

No constitution violations to justify. The separate delivery store and asynchronous dispatcher are required to satisfy durable history and prompt acknowledgment without coupling delivery volume to job configuration writes.
