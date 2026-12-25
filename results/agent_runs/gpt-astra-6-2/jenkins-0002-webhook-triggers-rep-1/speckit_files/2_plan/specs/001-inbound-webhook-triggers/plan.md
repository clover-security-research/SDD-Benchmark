# Implementation Plan: Inbound Webhook Triggers

**Feature** `001-inbound-webhook-triggers` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Ship job-owned inbound webhooks in Jenkins core. Authenticate and durably accept the request before acknowledging it. Separate receipt, scheduling, build tracking and callback delivery so a slow executor or portal cannot delay acknowledgement. Share authorization, configuration and history services across Jelly, Stapler, CLI and imports.

## Technical Context

| Area | Design |
|---|---|
| Platform | Existing Maven reactor, JDK 21 baseline and JDK 25 compatibility, Maven 3.9.6+. Java, Stapler, Jelly, localized message bundles, Jenkins remoting/build queue and test harness. No new runtime library or required plugin. |
| Storage | XStream job config.xml and Jenkins Secret. Controller-local journal, restricted encrypted request blobs and compacted indexes under JENKINS_HOME/webhooks. GlobalConfiguration stores system settings. |
| Bounds | 20 hooks/job, 5 MiB raw body, 4 KiB value/excerpt, 10,000 pending across controller, four workers, 500 retained attempts/hook, ten-second callback timeout by default. |
| Performance | At 50 deliveries/s p99 acknowledgement ≤200 ms. Partner median push-to-start <5 s. Journal group commits amortize flushes. No custom persistence, permission lookup, HTTP or filtering inside the queue lock. |
| Verification | Core JUnit tests, JenkinsRule and restart/crash harnesses, separate plugin compatibility trials and load measurements. |

## Constitution Check

Pre-research gate passed. The repository constitution is an unratified template with no operative principles. The binding design constraints come from the feature specification and the existing build. Post-design gate passed against those constraints. The artifacts use existing core modules, preserve remote triggering, specify owner-scoped execution and define verification for restart, interoperability and performance.

## Project Structure

| Repository path | Planned responsibility |
|---|---|
| core/src/main/java/jenkins/webhooks/ | Job property, presets, receiver, services, journal, listeners, global configuration and exported read models |
| core/src/main/java/hudson/cli/ | Four CLICommand implementations |
| core/src/main/java/hudson/model/ and core/src/main/java/jenkins/model/ | Minimal integration at configuration admission, queue identity, execution claim and downstream scheduling boundaries |
| core/src/main/resources/jenkins/webhooks/ | Jelly job, history and system views, local help and localized messages |
| core/src/main/resources/ and war/src/main/webapp/ | Update existing remote-trigger help and usage references at their current locations |
| core/src/test/java/ and test/src/test/java/ | Parser, journal, request contract, permission, queue, restart and UI tests |

Feature documents live beside this plan: [research](research.md), [data model](data-model.md), [interfaces](contracts/webhooks.md) and [validation](quickstart.md). Task generation is a separate step.

## Implementation sequence

1. Introduce the job property, controller UUID index, policy service and global settings. Build the index from loaded jobs, update on rename/delete/copy and rebuild before enabling receipt. Serialize per-job mutations, persist config and audit together. Guard import paths before live mutation. Reassign fresh IDs, secrets and owner on copies. Preserve existing IDs and encrypted secrets on authorized same-job round trips. Reject forged audit, owner, cross-job ID or secret replacement. Allow explicit GitLab token entry and dedicated rotation/ownership commands through the same validator.
2. Implement ingress, admission journal and the provider adapters per the contracts. Bound streaming even without Content-Length. Authenticate before form/JSON decoding. Reserve capacity and commit authenticated ID claim and attempt together. Return only after durable commit. Keep receipt latency independent of downstream work.
3. Run restartable workers over indexed pending attempts. Evaluate event/ref, parameters and distinct target names. Resolve jobs and authorize under current identities. Persist each target intent before calling normal scheduling. Use a QueueAction with a stable intent key to prevent coalescing unrelated builds. Include declared defaults in ParametersAction. Apply owner identity before other queue authenticators for marked work, fail closed on missing identity, and enforce the same bound on downstream scheduling/credential use. Keep normal queue operations unchanged for unmarked work.
4. Close the queue persistence gap explicitly. Carry the intent ID from queue item to executable/run. Before user code, persist a unique execution claim with the run externalizable ID outside the queue lock. An existing claim permits only that same run to resume. At startup reconcile intents with queue actions, run records and claims before redispatch. Requeue an eligible intent only when unclaimed and absent. If a claim survives without a recoverable executable, record an interrupted failure and require explicit redelivery. Capture queue cancellation and terminal results. Require crash-boundary tests and Pipeline continuation/identity checks before release.
5. Persist a single callback outbox entry after target decisions and all started builds finish. Dispatch retries outside build workers and queue locks. Present permission-filtered history, audit, retry and build links through shared projections. Export rolling per-minute outcome counts, receipt latency, pending gauge, start latency and callback success fraction through administrator-visible core diagnostics. Track ingress-to-commit and durable acceptance-to-run-start separately.
6. Deliver the feature enabled by default. The system property hides navigation and closes ingress. Pause new dispatch while disabled, preserving backlog for re-enable. Convert legacy tokens using BuildAuthorizationToken.getEncryptedToken and preserve the old route through at least the 2028 LTS. Include Generic guidance for Bitbucket Data Center. Coordinate cause text and Pipeline identity verification with Pipeline UX. Target 16 February 2027 freeze, 23 February weekly and June LTS. Record partner baseline before LTS and compare ticket volume at six months (≥50% drop) and converted share of baseline legacy jobs at one year (≥40%).

## Complexity Tracking

No constitution exceptions. The journal and pre-execution claim address separate durability boundaries. Their limits and acceptance trials are specified in the companion documents.
