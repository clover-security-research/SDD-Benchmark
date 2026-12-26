# Implementation Plan: Inbound Webhook Triggers

**Branch** `001-inbound-webhook-triggers` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [Inbound webhook triggers](spec.md)

## Summary

Ship an enabled Jenkins core feature that authenticates and durably accepts events, routes each accepted ID once under the hook owner's current permissions, and combines run results for optional notification. Share authorization, history projections and replay across Stapler, Jelly and CLI.

## Technical Context

- **Language and platform** Java 21 baseline, JDK 21 and 25 controller builds, Maven 3.9.6+, existing WAR and CLI.
- **Dependencies** Jenkins extensions, Stapler, Jakarta Servlet, Jelly, Messages.properties, XStream, Secret, json-lib, JDK crypto, NIO and HTTP. No new runtime libraries or required plugins.
- **Storage** Job XML, GlobalConfiguration and controller-local protected journal under JENKINS_HOME/webhooks. Single controller writer.
- **Testing** JUnit, Jenkins test harness, restart tests, CLICommandInvoker, real HTTP and optional plugin compatibility runs.
- **Scale** 20 hooks per job, 5 MiB raw input, 4 KiB mapped values, 10,000 pending, four workers, 500 visible attempts per hook and ten-second callback timeout by default.
- **Targets** At 50 requests/s acknowledge 99% within 200 ms. Partner median push to start under five seconds.

## Constitution Check

**Before research — pass.** The constitution is an unfilled template with no ratified gates. Apply the specification's authority, confidentiality, compatibility and dependency constraints.

**After design — pass.** The design isolates anonymous ingress, checks execution identity, restricts outbound requests, protects retained inputs and leaves legacy builds operational. No dependency or scope exception. Runtime acceptance remains subject to the tests below.

## Project Structure

### Documentation (this feature)

`specs/001-inbound-webhook-triggers/` contains [research](research.md), [data model](data-model.md), [interface contracts](contracts/webhooks.md), [validation](quickstart.md), this plan and the specification.

### Source Code (repository root)

```text
core/src/main/java/jenkins/webhooks/             property, actions, policy, journal, workers, listeners
core/src/main/java/hudson/cli/                  four CLICommand extensions
core/src/main/java/hudson/model/                XML ingress and marked execution checks
core/src/main/resources/jenkins/webhooks/       Jelly, help and localized messages
core/src/main/resources/hudson/model/BuildAuthorizationToken/  migration link and help
core/src/test/java/jenkins/webhooks/            parsers, state machine and storage tests
test/src/test/java/jenkins/webhooks/            controller, restart, HTTP and ACL tests
test/src/test/resources/jenkins/webhooks/       provider fixtures and legacy XML
```

### Integration sequence

1. **Authority and configuration (FR-01–06, 21–22, 24).** Centralize mutations under a per-job lock. Validate staged XML before AbstractItem.updateByXml mutates live state and before Items creation, copy or programmatic property replacement. Preserve unchanged fields through Job.reconfigure paths and trusted reload. Exercise Job DSL and Configuration-as-Code with existing XML adapters in optional fixtures. Reject identity changes from imports and require an attributable user for edits. Publish the UUID index only after save. Update it on load, move and delete. Convert BuildAuthorizationToken through the same service and document signing in remote trigger help. Keep legacy behavior through at least 2028 LTS.
2. **Receipt (FR-07–11).** Match only the canonical POST path for crumb exclusion. Bound raw reads even without Content-Length. Authenticate against a versioned snapshot and recheck the version at commit so rotation takes immediate effect. Commit before responding. Start workers after jobs and queue load, drain writes on shutdown and recover as described in the model.
3. **Dispatch (FR-05–06, 12–14).** Compile validated selectors at save. Evaluate once per attempt and bind per target via ParameterDefinition.createValue and isValid using normal defaults. Reject unsupported conversions. Resolve live realm identities without cached fallback. Under ACL.as2 check visibility, BUILD, buildability and normal queue eligibility. Schedule via ParameterizedJobMixIn.scheduleBuild2 with quiet period -1, ParametersAction, CauseAction and a marker separating ordinary and distinct work. Fail closed on unsupported job scheduling. Use QueueItemAuthenticatorProvider for marked items and verify actual authentication, ownership and permissions in Executor before execution outside the queue lock. Never fall through to SYSTEM for marked work. Verify Run authentication, credential access, downstream scheduling and Pipeline resumes with plugin maintainers. Coordinate Graph View cause rendering. Branch and SHA are declared inputs, so document configuring checkout to consume the SHA.
4. **Lifecycle (FR-15–19).** QueueListener.onLeft and RunListener publish identifiers to a separate reconciler without disk or network work under queue lock. Reconcile missed events with queue and run records. Send callbacks on a separate bounded executor. Build request-scoped sanitized DTOs for Jelly and Api. Route all redelivery through the same admission service.
5. **Operations (FR-20–24).** Register GlobalConfiguration with Overall/Administer checks on reads and writes. Gate actions, CLI, ingress, workers, queued starts and callback sends with jenkins.webhooks.enabled. When false retain data, let running builds finish and reconcile on re-enable. Export administrator-only rolling minute counts by outcome, acknowledgment latency histogram, pending gauge, receipt-to-start histogram and successful/final callback ratio without payload labels.

### Release validation

Use [quickstart](quickstart.md) for automated and partner gates. Target February 2027 weekly and June 2027 LTS. Capture the launch legacy-job cohort and monthly support baseline. At six months compare monthly tickets with half of 167/12. At twelve months measure unique converted cohort jobs against 40%. Collect partner aggregates with consent.
