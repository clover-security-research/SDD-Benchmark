# Validation after implementation

Use the checkout Go toolchain, Make and local etcd. Run from repository root. The proposed integration package and test names are implementation targets. The fixture must start an isolated kube-apiserver with audit capture, metrics and local TLS registry, signing, log and mirror fixtures. Seed test keys, signed and unsigned digests and signed provenance locally. Disable public egress.

```bash
./hack/install-etcd.sh
export PATH="$PWD/third_party/etcd:$PATH"
go test ./pkg/apis/verificationpolicy/... ./pkg/registry/verificationpolicy/...
go test -race ./plugin/pkg/admission/imageverification/...
make test-integration WHAT=./test/integration/imageverification
```

Confirm the integration output includes each scenario below. Compare recorded [decisions](contracts/admission.md) with client responses, stored Pod images and fixture request counters.

- **TestCoverage** Start disabled then enabled without bindings. Expect unchanged behavior and no registry calls. Bind release in one namespace. Exercise controller creates, updates, init and ephemeral images, mixed matches, wrong builder, wrong subject, missing fields and moved tags. Require all enforcing violations denied and compliant controls unchanged. Toggle namespace skip and compare with ineffective Pod skip.
- **TestRollout** Replay unsigned requests under Audit, Warn and Enforce. Check silent allow, one warning per distinct failure and denial. Combine conflicting bindings. Stall registry with a cold cache under Ignore then Fail. Verify ten-second total budget, independent unmatched request completion, fail-open counter and successful retry after recovery.
- **TestDelegation** Alternate 100 pinned submissions across two namespaces. Rotate A halfway using tenant credentials. Verify old and new signatures against current keys with zero cross-team errors. Reject foreign references and overrides. Check both missing parameter actions and reconstruct exemptions from audit alone.
- **TestIdentity** Use private roots only. Accept matching workflow and reject split identity pairs, bad chains and invalid inclusion under Ignore. Check credential order and absence of credentials at redirected hosts, trust endpoints and in diagnostics.
- **TestReuse** Warm one pinned image then repeat 50 times on one server within five minutes. Require zero further registry reads and 50 hits for one check each. Advance fake time beyond TTL and change policy, credentials and trust separately. Require misses. Repeat with a definitive denial.

## Operator rollout

Enable the gate on every API server and start with Audit. Protect namespace
annotations and binding writes with RBAC. A namespace with no matching binding
has no coverage. Check audit records for every workload namespace, then switch
to Warn so owners can correct violations. Replace Warn with Enforce and set
failurePolicy to Fail when registry and trust services are ready for outages
to block admission. Pin images by digest because tags can move after admission.
Evidence changes alone can remain invisible until cache expiry. Existing Pods
are never reevaluated. To roll back, disable the gate on every server. Stored
policies and bindings remain for reactivation, so review them before resuming.
