# Alpha interface contracts

## Kubernetes REST and CLI

Serve /apis/checkpoint.k8s.io/v1alpha1 with namespaced containercheckpoints and checkpointstores, cluster-scoped clustercheckpointstores, standard CRUD/list/watch, and responsible-writer /status. Reject malformed unions, conflicting defaults and immutable-field changes with field-specific Invalid responses. Reject unauthorized operations with Forbidden. Record asynchronous runtime or registry errors as conditions.

    kubectl checkpoint POD -c CONTAINER -n NAMESPACE [--forensic [--retain 400d] | --migrate]
    kubectl checkpoint download NAME -n NAMESPACE -o FILE

Creation prints the allocated checkpoint name and supports standard output formatting. Parse days as 24-hour intervals and reject conflicting flags or retention on ordinary captures. GET containercheckpoints/NAME/archive in the checkpoint namespace streams application/vnd.k8s.checkpoint.v1.tar from the immutable reference after authorization. Require Completed, including during a pending held deletion. Surface unavailable content and upstream errors. Cancel upstream reads on disconnect. Download uses a private sibling temporary file, verifies size and digest, closes then atomically renames. On failure remove partial output, preserve existing destination and return nonzero. Retry from byte zero.

| Principal | Contract |
| --- | --- |
| view, edit, admin | Aggregate read on checkpoints and namespace stores and get archive into view. edit adds all ordinary checkpoint verbs, admin adds namespace-store management. Cluster-store mutations are operator-only. Exclude status from tenant grants. |
| Bound checkpoint-responder | ClusterRole grants checkpoint create/get/list/watch/update, archive get and Pod get within binding scope. Grant an explicit retention-extension authorization checked on updates. Ordinary update permission alone cannot extend a hold. |
| Pod creator | Authorize creation in destination including controller-created Pods. A source namespace reference requires no source-user read grant. Apply normal destination admission, including Pod Security and applicable webhooks, to effective saved settings. |
| Control plane and node | Scope controllers by operation. Node authorizer graph relates assigned checkpoint to source node and referenced checkpoint to destination node via a bound Pod. Filter node watches by assignment, revoke on unbind/deletion, and restrict status transitions/fields via NodeRestriction. Broker scoped repository access or proxy transfers for authorized references without granting general Secret or checkpoint listing. |

## OCI transfers and probing

Resolve repository and reference under store policy. Use one OCI manifest with artifactType application/vnd.k8s.checkpoint.v1.tar and one unchanged tar layer of that media type. Validate descriptors, digest, length, compatible archive structure and summary for captures and imports. Accept compatible CRI tar contents regardless of origin. Producers with a raw tar must package it in the store first. Enforce streaming size limits for unknown lengths, bounded metadata parsing and safe handling of archive paths. Publish the manifest only after the complete blob is available.

Namespace transfers use the store Secret. For default-store node transfers resolve the operator credential provider against the selected repository. Configure separate operator pull credentials for API reads and scoped probe/cleanup credentials for controllers. On create and every configurable 60 seconds probe HTTPS discovery, authorized bearer challenge, then repository push via initiating and cancelling a disposable upload within one ten-second deadline. Configure a dedicated probe repository for a default store. Verify TLS with system roots or configured PEM trust. Restrict redirects, DNS-resolved destinations and token realms to operator-authorized services at every hop, re-scope credentials per authority and reject downgrade. Publish AuthFailed, RepositoryPermissionDenied, ConnectivityFailed, CertificateError or Timeout with sanitized URL, available HTTP status and at most 1 KiB of allowlisted response detail. Strip credentials, query strings and unsafe bodies.

## Kubelet and workload lifecycle

Configure checkpointRestore.enabled (defaults true when gated), local checkpoint directory, archive size limit, controller probe interval, ordinary TTL and forensic hold defaults. Use explicit runtime capability discovery and a typed restore input to CRI CreateContainer with sandbox, verified local archive, expected base image and destination container configuration. Runtime must inspect and validate compatibility before process execution. Require support for fresh destination environment, mounted volumes and projected ServiceAccount token, including exclusion of stale source credentials. Fail closed if these semantics cannot be provided. Resume compatible identity, groups, capabilities, privileges, profiles, mounts, process tree, memory and open descriptors. Socket state may be recorded without guaranteeing live connections.

For an unavailable checkpoint, retain a waiting container (ContainerCreating with CheckpointNotReady detail) and reconcile on change. For late readiness, perform privileged control-plane admission evaluation of the effective Pod before issuing a restore authorization bound to Pod UID, admitted spec, container and digest. Deny when policy cannot be evaluated faithfully. Recheck actual archive against the authorization at execution. Emit RestoreSettingsDiffer for submitted differences, RestoreFailed for incompatibility or denied effective settings. Never route a failed restore to ordinary create. Share verified bytes per node using single-flight fetch, atomic cache publication and active pins.

Opt in a Job by setting checkpoint.k8s.io/migrate-container on the Job to a template container name. Scheduler publishes a deadline-bearing notice before victim deletion, and the controller creates a Migration capture after checking owner and opt-in. Enforce deadline independently of upload retries. On expiry allow normal preemption. Inject the completed checkpoint only into the claimed replacement Pod for this handoff. Explicit --migrate uses the same capture/stop semantics.

## Observability

Register checkpoint_captures_total (purpose,result), checkpoint_capture_duration_seconds, checkpoint_archive_bytes, checkpoint_restores_total (result), checkpoint_restore_duration_seconds and checkpoint_store_probe_total (result) with component-base. Record terminal outcomes once per observed operation and use bounded label values. Emit Captured, Uploaded, Imported, CaptureFailed and ArchiveDeleted for checkpoints and Restored, RestoreFailed and RestoreSettingsDiffer for Pods. Exercise API audit metadata for create/update/delete and archive GET, including denied requests.
