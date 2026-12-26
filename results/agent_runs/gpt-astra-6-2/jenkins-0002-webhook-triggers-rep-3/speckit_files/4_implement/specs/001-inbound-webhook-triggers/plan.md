# Implementation Plan: Inbound Webhook Triggers

**Feature** `001-inbound-webhook-triggers` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Ship a controller-side webhook receiver in Jenkins core. Each job owns its hook configuration. The receiver authenticates the original request and commits its delivery before replying. Workers evaluate an immutable configuration snapshot, check live authority, dispatch ordinary Jenkins builds and track completion. Operators and job readers inspect delivery history through permission-filtered views of the same records.

## Technical Context

| Area | Design |
| --- | --- |
| Language and build | Java, JDK 21 baseline, Maven reactor (3.9.6+), existing Jenkins WAR. Use the checkout's Jelly, Stapler, localized Messages and form controls. |
| Dependencies | Core extension points, JDK crypto, JSON and XML facilities already shipped by core, Jenkins proxy and CLI API. No new runtime dependency or required plugin. |
| Storage | JobProperty in job config.xml, controller GlobalConfiguration, private journal and bounded evidence files under JENKINS_HOME/webhooks. Queue and Run retain delivery correlation actions. |
| Testing | Core unit tests for provider adapters, binding, redaction and state transitions. Jenkins test harness for real HTTP, queue identity, restart, CLI, XML, permissions and UI. Optional plugin integration matrix exercises Pipeline, Graph View, Job DSL and JCasC. |
| Capacity | 20 hooks/job. At most 10,000 accepted deliveries awaiting dispatch controller-wide, four workers by default. History defaults to 500 per hook. Stream a maximum of 5 MiB per receipt. |
| Performance | At 50 receipts/s measure sender p99 ≤200 ms and partner median push-to-start <5 s. Use group commit and event-driven build tracking. Never wait for builds, callbacks or queue locks in receipt. |
| Deployment | Controller and ordinary agents on supported Jenkins platforms. Default enabled, JVM switch jenkins.webhooks.enabled=false removes entry points and stops consumption. Resume durable work when re-enabled, rechecking authority. |

## Constitution Check

**Before research:** The constitution in `.specify/memory/constitution.md` contains unratified template fields only. It imposes no project-specific gates. Apply FR-027 dependency constraints, existing core extension conventions and the security and interoperability conditions in the specification.

**After design:** Pass for planning. Storage, ingress, scheduling and administration use the existing reactor and runtime. Owner identity, import authorization, private replay evidence, queue recovery and callback disclosure have explicit design and validation coverage. Build, performance and plugin compatibility are implementation acceptance gates.

## Project Structure

| Repository location | Planned change |
| --- | --- |
| core/src/main/java/jenkins/webhooks/ | Hook property/service, provider adapters, receipt, journal, recovery, dispatch, queue/run listeners, delivery projections, callback and global settings. |
| core/src/main/java/hudson/cli/ | Four CLICommand extensions delegating to the same management service. |
| core/src/main/java/hudson/model/ | Integrate staged job XML authorization and queue identity/correlation where existing hooks cannot guarantee owner execution. |
| core/src/main/resources/jenkins/webhooks/ | Job action, delivery detail, configuration, one-time secret and global settings Jelly views, help and localized strings. |
| core/src/main/resources/hudson/model/BuildAuthorizationToken/ | Conversion action and remote-trigger help. Link migration instructions from the existing remote API help and coordinate external handbook updates. |
| core/src/test/java/jenkins/webhooks/ and test/src/test/java/jenkins/webhooks/ | Unit and controller integration suites respectively, with fixtures under corresponding test resources. |

Design artifacts are [research](research.md), [data model](data-model.md), [receipt and callback contract](contracts/delivery.md), [management contract](contracts/management.md) and [validation guide](quickstart.md).

## Implementation sequence and release evidence

1. Establish job configuration, protected storage, actor-aware mutation/import and ownership rules first (FR-001–005, 024–025). Assign new identifiers on job copy. Keep a UUID-to-job index synchronized on load, rename, move and delete. Preserve URLs on rename and invalidate deleted hooks immediately.
2. Implement preset parsing, bounded ingress and durable claim/replay with concurrent retry and restart fixtures (FR-006–016, 023). Record counters per minute by outcome, a receipt-to-durable-commit latency histogram and a pending-dispatch gauge. Publish controller-scoped snapshots under the administrator Webhooks settings and expose time-to-build-start and terminal callback success/total counters there.
3. Add mapping, owner-aware scheduling, per-target correlation and completion tracking (FR-003–004, 009, 014, 016–017). Exercise primary and secondary permission loss, queue refusal and partial dispatch before enabling callbacks.
4. Add callback policy, delivery details, audit, administration and metrics (FR-017–022, 025–027). Use one disclosure projection for Stapler, CLI and API. Bound history independently of active recovery state.
5. Validate configuration round trips and migration (FR-024, 028). Ship a signed Generic curl example, document compatible Bitbucket Data Center senders and retain legacy token builds through at least the 2028 LTS. Coordinate Pipeline Graph View cause rendering with Pipeline UX. Exercise old job XML with no hooks and master-switch rollback.
6. Before the 16 February 2027 freeze, run the acceptance guide and review timing and recovery evidence. Target 23 February weekly and June 2027 LTS. At participating installations baseline ticket counts and legacy-token job counts before deployment. Compare equivalent support periods six months after LTS (≥50% reduction), and track converted baseline jobs after one year (≥40%). Validate filtered-event diagnosis with an Item/Read developer and no controller logs.

### Release measurement handoff

Before deployment, each participating installation needs a dated inventory of legacy-token jobs and its webhook-related ticket count for the preceding six months. Use stable job identifiers to follow the original cohort through renames. At six months after the June 2027 LTS, compare equivalent six-month ticket counts for SC-003. At one year from availability, divide confirmed conversions by the original legacy-job count for SC-004. Record missing observations and retired jobs separately. The implementation workspace has no partner inventory, support tracker or external handbook assignment. Those baselines, partner timing and publication arrangements remain open.
