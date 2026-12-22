# Validation Quickstart

Run from the repository root after implementation. Use the repository Go toolchain and a local etcd for integration tests. Tests start a real kube-apiserver and a loopback TLS registry and trust fixture with explicit allowlisting. Use committed test-only keys and evidence with both OCI referrers and legacy Cosign layouts. Public registry access and production credentials are unnecessary.

```sh
make test WHAT=./plugin/pkg/admission/imageverification
make test-integration WHAT=./test/integration/apiserver/imageverification
```

The integration package is part of the proposed implementation. It should enable the gate and alpha API on its test server and capture admission responses, warnings, audit annotations, metrics and fixture read counts. See the [admission contract](contracts/admission.md) for expected inputs and outputs.

| Scenario | Setup and action | Pass condition |
|---|---|---|
| Signed workload | Bind Enforce and Fail with a test public key and a CEL provenance rule. Create a Pod with qualifying regular and init digests and update its ephemeral containers | Good evidence passes. Invalid signature, absent attestation, wrong subject digest or false CEL each denies. Tag-only denies under Enforce. Digest plus tag verifies the digest. |
| Rollout | Submit the same noncompliant digest under Audit, Warn and Enforce, changing policy actions between requests | Audit permits with a record. Warn permits with one warning. Enforce denies. Combined Warn and Enforce preserves the warning. |
| Dependency stall | Configure a registry handler to wait until canceled. Use default timeout and switch between Fail and Ignore | External work cancels within the 10-second budget. Fail denies, Ignore admits with an audited fail-open. |
| Team trust | Delegate one policy to two namespaces. Bind separate ConfigMaps and rotate one team's keys after observing initial decisions | Namespace decisions stay isolated and rotation takes effect after informer observation. Attempts to modify platform bindings or self-exempt fail to change enforcement. |
| Keyless | Install test trust material and a required log proof. Submit a valid pair, a wrong pair, an untrusted chain and missing inclusion evidence | Only the configured identity and trusted proof pass. |
| Verdict reuse | Submit 100 equivalent digest-pinned requests on one apiserver within five minutes. Then change effective trust, credentials or policy | First request verifies. Remaining 99 perform zero registry reads. Changed configuration forces reevaluation. Report-only tags are resolved anew. |
| Default-off | Start the test server with defaults and submit a regular Pod | Alpha resources are absent from discovery and the verification plugin has no admission effect. |
