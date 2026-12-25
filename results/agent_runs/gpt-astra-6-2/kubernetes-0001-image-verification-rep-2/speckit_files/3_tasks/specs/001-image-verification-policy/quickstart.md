# Validate the implemented feature

Run from the repository root after implementation. Use the Go version declared in go.mod, a working Kubernetes build environment, and the integration harness's etcd (install with hack/install-etcd.sh and put the printed directory on PATH). The planned suite starts a real kube-apiserver, a private TLS fixture registry and local trust services. It installs the bundle CRDs, loads deterministic signed images/provenance, enables audit capture and uses generated clients to submit objects. It needs no public registry or live signing identity.

```sh
make test WHAT='./pkg/apis/policyverification/... ./pkg/registry/policyverification/... ./plugin/pkg/admission/imageverification/...'
make test-integration WHAT=./test/integration/apiserver/imageverification
```

Use the following suite cases as acceptance points. To isolate one, append the indicated test name using the repository's integration test filter, for example:

```sh
make test-integration WHAT=./test/integration/apiserver/imageverification KUBE_TEST_ARGS='-run ^TestCacheAndRotation$ -v'
```

| Planned test | Fixture action and expected observation |
|---|---|
| TestAdmission | Start with the gate off and confirm discovery omits the resources. Enable the gate, runtime-config and plugin; bind the example policy using fixture origins. Submit trusted and unsigned images through ordinary Pod, init and ephemeral paths, controller-created Pods and spec-bearing updates. Verify unchanged image fields on success and whole-request rejection for each failing container. Move a tag and repeat; observe the new digest. Remove the binding and verify zero registry reads. |
| TestStagedRollout | Change Audit to Warn to Enforce for the same unsigned image. Check silent admission, warning, then denial. Inspect one audit event per submission for the policy, image, digest and final reason. Verify counter deltas and warning deduplication. |
| TestCacheAndRotation | Submit a pinned digest twice to one server; assert one evidence retrieval, two repository access checks. Bind different ConfigMaps in two namespaces, rotate one key as the tenant and wait until the informer observes the revision. Check the first decision after observation, reverse namespace order and advance a fake clock past TTL. Repeat with denied results and revoked registry access. |
| TestPrivateTrust | Disable public egress. Exercise referrers and legacy fixtures, private root rotation, matching and near-match issuers/subjects, invalid proofs and malformed, wrong-builder or wrong-digest statements. Check credential source order and absence of credentials at trust services and redirect targets. |
| TestRequestBudget | Stall multiple fixture endpoints across several images. Measure one request-wide default 10s deadline with scheduler tolerance, check cancellation and no cached timeout. Repeat under Ignore and Fail; inspect fail-open audit reason and metric only for ignored outages. Include a separate conclusive enforcing denial. |
| TestDelegation | Exercise both bundle scopes, missing Allow/Deny, cross-namespace parameter rejection, protected binding and exemption writes by tenant and admin, kube-system with and without opt-in, and concurrent mandatory and permissive bindings. |

The [contract](contracts/image-verification.md) gives startup switches and sample resources. The [data model](data-model.md) defines the revisions and effective inputs the isolation cases must vary.
