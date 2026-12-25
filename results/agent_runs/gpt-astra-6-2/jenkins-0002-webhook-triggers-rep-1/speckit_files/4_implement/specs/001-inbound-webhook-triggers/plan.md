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

## Release measurements

| Checkpoint | Target | Measurement |
|---|---|---|
| Feature freeze | 16 February 2027 | Review receipt durability, queue-lock profile and compatibility trial results. |
| First weekly | 23 February 2027 | Record the released weekly version and partner push-to-start samples. |
| LTS baseline | Before June 2027 LTS rollout | Record the partner cohort, eligible legacy job count, ticket categories, baseline ticket window and ticket count. |
| Six-month follow-up | December 2027, six months after actual LTS rollout | Compare ticket counts in equivalent windows for the baseline cohort. Target at least a 50% reduction. |
| One-year follow-up | June 2028, one year after actual LTS rollout | Count converted baseline legacy jobs. Target at least 40% of the baseline. |

Partner inventory, issue counts and production timestamps require the participating installations and support tracker. Baseline values are pending collection.

### Controller trial observations

The first ten-minute trial sent 30,000 requests at 50 requests per second. The sender observed 11,680 durable acknowledgments, 18,103 backlog responses and 217 client timeouts. Accepted-request p99 was 6.72 seconds, above the 200 ms target. After restarting with the receiver disabled, the audit accounted for every acknowledged delivery and found zero repeated builds. The trial prompted changes to group journal and evidence writes and to bound reconciliation work.

A separate JDK 25 controller loaded the Pipeline, Graph View, Job DSL and Configuration as Code plugins. An accepted Pipeline resumed the same build after a controller restart and completed successfully. Graph View displayed its webhook cause. The Job DSL and Configuration as Code round trips preserved the configured hook.

A second signed Pipeline used Credentials Binding and then scheduled a downstream Pipeline through the Pipeline Build Step plugin. The asynchronous job authentication lookup returned the hook owner in both runs. Both builds completed successfully. When a job-only credential request cannot distinguish concurrent runs belonging to different principals, the implementation denies that lookup.

One-minute Flight Recorder samples compared direct parameterized scheduling with marked scheduling at the same offered rate. Both profiles showed contention in the job permalink cache. In the intermediate packed-evidence build, 1,978 monitor events at evidence writes averaged 168 ms. After moving the writes to the group-commit writer, that site disappeared from the top contention sites. The final sample contained 29 admission-monitor events averaging 31 ms. These are monitor wait samples. They do not measure queue-lock hold time directly.

The intermediate packed-evidence trial also sent 30,000 requests in ten minutes. The sender received 13,104 acknowledgments and 16,896 backlog responses. Acknowledgment p99 was 2.05 seconds. The restart audit found all 13,104 acknowledged IDs, zero repeated builds and 9,998 pending deliveries.

The focused JDK 21 run passed 40 tests covering the webhook feature, legacy conversion and existing CLI build behavior. The focused JDK 25 run passed with one existing CLI test skipped. The JDK 21 and JDK 25 quick reactor builds produced the core and WAR artifacts.

The next group-writer trial acknowledged 13,587 of 30,000 requests. Acknowledgment p99 was 1.80 seconds. At shutdown two trailing journal frames were unreadable on restart. A read-only audit of the remaining 8,602 frames and build records accounted for all acknowledged IDs and found zero repeated builds. Normal startup failed for that trial. The dispatcher now stops staging work and drains committed admissions before Jenkins releases controller services.

The post-fix ten-minute run sent 30,000 signed requests at 50 per second. It returned 14,906 acknowledgments and 15,094 backlog responses. Accepted-request median was 124 ms and p99 was 722 ms, above the 200 ms target. Normal restart with receipt disabled recovered all 14,906 acknowledged IDs. The audit found 10,000 pending deliveries, 2,093 distinct started builds and zero repeated builds. The partner latency, reader acceptance and support-ticket measurements are still outstanding.

In the final storage format, each batch appends encrypted evidence and its state records to the same file and forces that file once before acknowledgment. Checkpointing moves the evidence to the archive before retiring the log. Tests on JDK 21 and 25 covered a truncated evidence frame, replay from the previous commit, and evidence recovery from a checkpoint.

The final-format ten-minute trial returned 13,362 acknowledgments and 16,638 backlog responses. The median was 194 ms and p99 was 1.96 seconds. The restarted controller recovered every acknowledgment. The audit found zero repeated builds, 2,088 distinct started builds and exactly 10,000 pending deliveries. Flight Recorder captured 408 slow journal force operations in its one-minute sample, with a sampled p99 of 795 ms. Other files on the same controller had a sampled force p99 of 737 ms. The 200 ms sender-p99 criterion remains unmet on this host.

On a separate JDK 21 controller, the final WAR preserved the hook through Job DSL and CasC updates. A signed Pipeline paused, resumed its original run after controller shutdown, used a bound credential and scheduled a downstream Pipeline as the hook owner. Both builds succeeded. The Graph View stages page displayed the sender delivery ID in the webhook cause. Pipeline UX team review and design-partner acceptance require external participation.

The full reactor runs reached all 2,556 functional tests on each JDK. JDK 21 reported four failing cases and JDK 25 reported three. The cases involving job-type import diagnostics and shutdown cleanup passed on both JDKs after their fixes. The remaining case, `lib.layout.IconTest.testBallColorTd`, failed on trailing whitespace in both the feature checkout and an unmodified checkout using the same reactor invocation. All focused webhook tests passed on the final storage format on both JDKs.
