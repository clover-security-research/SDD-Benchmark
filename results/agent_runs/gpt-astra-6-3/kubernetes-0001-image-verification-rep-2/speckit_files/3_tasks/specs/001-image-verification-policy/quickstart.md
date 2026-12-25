# Validation after implementation

Use a Linux checkout with the repository Go toolchain, make and etcd on PATH. From the repository root install the test etcd if needed and run the planned suites.

```sh
hack/install-etcd.sh
export PATH="$PWD/third_party/etcd:$PATH"
make test WHAT="./pkg/apis/imageverification/... ./pkg/registry/imageverification/... ./plugin/pkg/admission/imageverification/..."
make test-integration WHAT=./test/integration/imageverification
```

The proposed integration package starts disposable API servers with audit capture, warning collection, local HTTPS registry and private trust fixtures, test-generated keys, bundle CRDs and isolated namespaces. Use the [contract](contracts/admission.md) for flags and policy input. No public network or production credentials should be needed. Run individual scenarios with these planned test names.

```sh
make test-integration WHAT=./test/integration/imageverification KUBE_TEST_ARGS='-run TestEvidenceMatrix -count=1'
make test-integration WHAT=./test/integration/imageverification KUBE_TEST_ARGS='-run TestTeamRotation -count=1'
make test-integration WHAT=./test/integration/imageverification KUBE_TEST_ARGS='-run TestOutageAndCache -count=1'
make test-integration WHAT=./test/integration/imageverification KUBE_TEST_ARGS='-run TestRollout -count=1'
```

1. **EvidenceMatrix (SC-001)**. Compare disabled and unmatched controls with enabled Enforce/Fail. Assert zero external calls for controls. Submit regular, init and ephemeral cases through real create and update endpoints. Check unchanged compliant images, denied updates preserving stored state, both evidence layouts, missing or malformed signatures, wrong digest, builder, issuer, chain and proof. Move a tag between requests and check the new digest. Repeat with tag plus digest and expect no tag resolution.
2. **TeamRotation (SC-002, SC-005)**. Alternate 100 pinned submissions between two namespaces with opposite keys. Swap one team's key halfway through as its owner. Compare every result with current trust. Reject foreign references and action overrides. Exercise both missing parameter actions and a second enforcing binding.
3. **OutageAndCache (SC-003–004)**. Count evidence fetch rounds for 20 pinned creates on one server within five minutes. Expect one cold round and 19 hits. Repeat for denials. Advance a fake clock beyond TTL, stall the service and measure cancellation at the default 10s deadline. Check Ignore and Fail alongside unrelated successful requests. Restore service and verify a fresh lookup. Check credential order, redirect restrictions and secret redaction.
4. **Rollout (SC-005)**. Replay duplicate unsigned images through Audit, Warn and Enforce. Expect silent allowance, one warning per violation and denial respectively. Reconstruct all locations and ignored outages from audit alone and compare metric deltas. Check exemption addition and removal, control-plane opt-in and denial precedence over ignored errors.
