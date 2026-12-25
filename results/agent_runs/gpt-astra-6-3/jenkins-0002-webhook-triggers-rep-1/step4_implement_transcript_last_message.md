Implemented the inbound webhook feature in the working tree, including signed delivery intake, configuration, routing, history, replay, callbacks, CLI commands, and tests.

**Validation passed**
- Maven reactor build and Checkstyle
- JDK 21 — 27 tests passed
- JDK 25 — 22 tests passed on the earlier revision

**39 of 51 tasks are marked complete.** Remaining work includes grouped journal writes, Pipeline identity and credential enforcement, crash-recovery coverage, and load and compatibility validation. Pipeline dispatch remains blocked pending identity verification.

The load test was skipped because no isolated endpoint was configured. Release limitations are documented in `docs/webhooks.adoc`.

No changes were committed or pushed.