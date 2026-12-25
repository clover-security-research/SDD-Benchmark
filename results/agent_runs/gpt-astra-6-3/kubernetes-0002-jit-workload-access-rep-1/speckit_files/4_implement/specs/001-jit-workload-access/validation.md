# Workload access validation

## Environment and scope

The integration harness starts kube-apiservers sharing real etcd storage. It uses TLS and real client-go transports against a simulated kubelet. Authorization probes use stable impersonated UIDs, a trusted reviewer group and a control namespace without the enrollment label. Administrative fixtures have elevated permissions for provisioning. They cannot establish that pilot users have the intended effective RBAC permissions.

The checkout registers Kubernetes 1.38 features. The disabled alpha gate starts at 1.38 because a 1.39 registration failed the repository's feature-registration check. The API additionally requires runtime configuration. The test configuration appends WorkloadAccess after RBAC.

## Measurements

- The ten-test integration run took 124.956 s including server startup and teardown. Both single-use races produced exactly one output stream, one charged session and matching evidence. The SPDY run took 27.48 s and the WebSocket run took 9.70 s. Those times include fixture startup.
- A delegated WebSocket command held open upstream disconnected 77.64 ms after revocation began. This is one observation against a 30 s bound.
- A separate expanded credential run passed in 18.79 s. A third server started after issuance recognized the credential. The probe reached upgrade validation after a two-hour clock advance and an extension, then failed authorization after scope removal despite another active grant. At the eight-hour ceiling it was rejected.
- The in-memory concurrent reservation and commit benchmark took 346 ns/op. Marshaling 128 KiB chunks retained about 131,156 bytes per chunk before storage overhead. Throughput was 879 MB/s without a delay and 91 MB/s with a simulated 1 ms synchronous delay. These microbenchmarks exclude etcd replication, network costs and API authorization.
- The restricted-namespace test rejected creation by an unrelated identity and a changed debug image, then verified the controller's pod UID binding. The admission unit cases include ephemeral containers and token automount.
- An early WebSocket test delivered all output but failed finalization because request cancellation was treated as lost capture. The corrected implementation tracks failed writes separately. Normal SPDY and WebSocket recordings finalized with both identities and no gap. Injected storage failure stopped further writes and canceled the session.

## Pilot criteria

| Criterion | Evidence and limits |
|---|---|
| SC-01 | The opt-in e2e drill requires nine timely successes in ten attempts. No live kubelet cluster or human reviewer was available to measure time to first shell. |
| SC-02 | No unexpected admissions in the tested scope probes. One winner per race and one measured delegated cutoff. This does not establish every network failure bound. |
| SC-03 | The transport tests compared recorded output with client output. The synthetic capture test covers chunk boundaries and failure. Independent replay still needs a pilot. |
| SC-04 | Separate test identities exercised review. Independent team-lead approval and incident-commander replay remain unverified. |
| SC-05 | Repeated reviews left counters unchanged. The control namespace and unrelated operation remained unauthorized. Live pilot comparisons with existing cluster policy remain outstanding. |

The isolated quickstart requires a disposable cluster with Dana, Lee and viewer contexts, a kubelet, and independent participants. This workspace has no configured kubeconfig for those contexts. The e2e drill uses KUBE_WORKLOAD_ACCESS_E2E_REVIEWER_GROUP. Keep production enrollment disabled pending the pilot.

## Final checks

- `make update` completed all seven stages, including compatibility data and OpenAPI discovery. A previous run had stopped during documentation generation while source edits were underway.
- `make test WHAT='./pkg/registry/access/... ./pkg/controller/workloadaccess ./staging/src/k8s.io/kubectl/pkg/cmd/access'` passed 18 race-enabled tests in 1.627 s. The additional retention visibility test passed in the subsequent registry suite. This test simulates the partially deleted state by leaving a child visible in storage while the parent is marked for collection.
- `make test-integration WHAT=./test/integration/workloadaccess` passed all 11 tests in 140.487 s. The first port-forward run exposed an HTTP 500 on tunneled WebSocket upgrade. After adapting the in-process SPDY handshake, both transports echoed seven bytes each way and stored counts without payload. An unbound reader was denied and a role granting only parent reads could list evidence.
- Targeted API validation, Pod Security admission, kube-apiserver authorization and options, RBAC bootstrap policy, pod REST, controller, and CLI suites passed. The recovery tests cover a lost watch and a missing recording header during storage failure.
- `go build ./cmd/kube-apiserver ./cmd/kube-controller-manager ./cmd/kubectl ./test/e2e/auth` and `git diff --check` passed.

T052 and T053 remain open for the live pilot portions. The automated drill, benchmarks, and local verification are complete. No live timing pass rate, human approval or independent human replay result is claimed.
