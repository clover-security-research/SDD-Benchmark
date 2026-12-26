# Phase 0 research

## Job lifecycle

**Decision** Use a JobProperty with a descriptor and a TransientActionFactory for Job. Preserve the property on unrelated form submissions. Compare incoming changes with a trusted snapshot before publication.

**Rationale** In core/src/main/java/hudson/model, Job restores property ownership on load. AbstractItem.updateByXml unmarshals into a live object for both XML POST and UpdateJobCommand. A post-save check is too late.

**Alternatives considered** A Trigger alone misses jobs without trigger support. A separate configuration database loses job XML round trips.

## HTTP and inputs

**Decision** Use UnprotectedRootAction, exact-route CrumbExclusion, JCA Mac and MessageDigest.isEqual, strict UTF-8 and a bounded JSON reader with a small path tokenizer.

**Rationale** CrumbFilter calls exclusions before looking up form parameters. Preserve bytes through the servlet filter chain and test against the real WAR. Core supplies json-lib for output but its permissive input syntax needs strict validation.

**Alternatives considered** Request parameter binding can consume form bytes. General expression engines exceed the grammar and dependency budget.

## Durability

**Decision** Use forced, checksummed append records per controller with group commit, encrypted payloads and compacted snapshots. Deduplicate under the same writer that commits receipts.

**Rationale** The queue and receipt log lack a shared transaction. Persist intent first and reconcile uncertain submissions by stable identity. Favor a visible failure over repeating an uncertain build.

**Alternatives considered** An in-memory executor loses acknowledged work. Rewriting job XML per request introduces contention and unbounded configuration churn.

## Execution

**Decision** Use ParameterizedJobMixIn, a persisted Queue.QueueAction and owner authentication with a final Executor check.

**Rationale** hudson/model/Queue.java checks actions on both sides when folding. Item.authenticate2 accepts the first provider result and otherwise uses task defaults. Executor.java obtains that identity before running work.

**Alternatives considered** ACL.as2 around scheduling alone cannot govern execution. A cause alone cannot separate queue entries. Verify asynchronous Pipeline identity with plugin integration tests.

## Notifications

**Decision** Use hudson/ProxyConfiguration.newHttpClientBuilder with manual redirects, an empty initial HTTPS allowlist and durable retry deadlines.

**Rationale** newHttpClient enables automatic redirects. Each location needs fresh authorization before transmitting results. Query overrides lack body integrity.

**Alternatives considered** Automatic redirects bypass destination checks. Synchronous reporting delays dispatch. Use delays of 1, 5 and 30 seconds to bound retries.

All design choices are resolved. Plugin interoperability and performance require validation on the built feature.
