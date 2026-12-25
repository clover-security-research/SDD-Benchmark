# Validation after implementation

Use a disposable Linux cluster built from the implementation with two compatible CRI nodes, CRIU/runtime support, an HTTPS OCI registry supporting manifest deletion, jq and sha256sum. Enable ContainerCheckpoint and ContainerCheckpointAPI on participating components plus checkpoint.k8s.io/v1alpha1 on the API server. Use the matching kubectl. Provision a default store, node provider, API pull credential and controller probe/cleanup identity as described in [contracts/interfaces.md](contracts/interfaces.md). Use a test workload that generates a random in-memory value once at process start and serves it at /value on port 8080. Set IMAGE to its immutable base image.

    kubectl create namespace cp-test
    kubectl -n cp-test run source --image="$IMAGE" --restart=Never
    kubectl -n cp-test wait pod/source --for=condition=Ready --timeout=2m
    value() { kubectl get --raw "/api/v1/namespaces/cp-test/pods/$1:8080/proxy/value"; }
    original=$(value source)
    cpname=$(kubectl -n cp-test checkpoint source -c source -o jsonpath='{.metadata.name}')
    kubectl -n cp-test wait "containercheckpoint/$cpname" --for=jsonpath='{.status.phase}'=Completed --timeout=5m
    kubectl -n cp-test checkpoint download "$cpname" -o capture.tar
    digest=$(kubectl -n cp-test get containercheckpoint "$cpname" -o jsonpath='{.status.archive.digest}')
    echo "${digest#sha256:}  capture.tar" | sha256sum -c -
    test "$(value source)" = "$original"

As a Pod creator, create a restored Pod using the same image and test its memory.

    kubectl -n cp-test run resumed --image="$IMAGE" --restart=Never --overrides="{\"spec\":{\"containers\":[{\"name\":\"source\",\"image\":\"$IMAGE\",\"restoreFrom\":{\"checkpoint\":{\"name\":\"$cpname\"}}}]}}"
    kubectl -n cp-test wait pod/resumed --for=condition=Ready --timeout=2m
    test "$(value resumed)" = "$original"

## Acceptance exercises

| Exercise | Procedure and expected observation |
| --- | --- |
| Policy and races | Annotate with kubectl -n cp-test annotate pod/source checkpoint.k8s.io/policy=Never. Submit diagnostic, forensic and migration captures using their respective identities. Inspect conditions for PolicyNever and inventory the node directory and registry for zero new archives. In a separate unprotected run, overlap two requests, restart the container after assignment and verify serialization and instance mismatch. |
| Evidence | As a bound responder run kubectl -n cp-test checkpoint source -c source --forensic --retain 400d on an unprotected Pod. Download and hash. As admin request deletion with --wait=false, attempt a shorter hold and finalizer removal. Repeat the download. Integration tests advance a fake clock through day 400 and confirm deletion completes only after expiry, including registry-outage retry. |
| Warm rollout | Set a Deployment template's restoreFrom.checkpoint to the source namespace and name. Scale to 40. Query /value per Pod, check destination token/volume fixtures, compare verified fetches per node and measure rollout per-Pod time to Ready against a cold run on comparable capacity (target median 14 s, reported cold 7 m 40 s). Repeat a restore with StatefulSet. |
| Preemption | On two compatible nodes run a checkpoint-opted Job with a monotonically increasing training step. Trigger victim selection with a higher-priority workload and a two-minute notice. Record source step, upload commit, stop and replacement-node resume. Repeat with registry failure and observe the source still running before its allocation ends. |
| Store diagnosis | Apply a team store with an invalid registry login. Watch kubectl get checkpointstores -w and inspect status with -o yaml. Expect AuthFailed within one minute with sanitized step detail. Correct the Secret and confirm Ready on the next probe. |
| CI import and last reference | Publish a compatible external tar as the contracted OCI artifact. Apply two ContainerCheckpoints with spec.source.import.reference and the same storeRef. Compare Completed layer digests, restore without a source Pod, delete one and download the other. Delete the last and verify manifest removal after cleanup. |
| Failures and access | Exercise unready-to-ready, incompatible image/runtime, denied effective privilege, absent mount, truncated download, oversized tar and redirected registry. Check waiting/failure reasons, absence of cold starts and preservation of existing output. Verify view can download, unrelated nodes cannot fetch, and audit events omit content. |

Run focused automated checks from the repository root after implementing the proposed packages and suites.

    make test WHAT='./pkg/apis/checkpoint/... ./pkg/registry/checkpoint/... ./pkg/controller/checkpoint/... ./pkg/kubelet/kuberuntime ./plugin/pkg/auth/authorizer/node'
    make test-integration WHAT=./test/integration/checkpoint
    make verify

For the gate-off matrix, check API discovery omits the group and run existing kubelet checkpoint tests with the legacy gate on. Inspect metrics and Events during each positive and negative scenario against the [interface contract](contracts/interfaces.md).
