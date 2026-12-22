# Phase 0 research

## API, persistence and limits

- **Decision** — Follow built-in admissionregistration versioning, REST strategies, generated clients and resource-specific storage. Enforce the shared cap at persistence using a private per-namespace count and an etcd transaction that compares the count revision and commits the object and count together. Count terminating configurations until physical deletion. Route normal writes, dry-run checks, deletion and collection cleanup through the same limit implementation.
- **Rationale** — A shared limit must hold across both kinds and across API server replicas. Kubernetes has independent storage prefixes for distinct resources and its standard storage interface operates on individual objects. Use a narrowly scoped etcd storage extension with existing key preparation, codec, transformer, and watch behavior. When enabling writes, require every serving API server to use the same configured cap. Lowering the cap preserves existing objects and blocks new creates until usage drops below the cap.
- **Alternatives considered** — Per-kind ResourceQuota counters implement separate ceilings. An informer count or count-before-create check leaves a concurrency race. Per-process locks cannot coordinate API server replicas.
- **Repository basis** — `pkg/registry/admissionregistration/rest`, `pkg/apis/admissionregistration`, `staging/src/k8s.io/apiserver/pkg/storage/etcd3`.

## Membership, matching and ordering

- **Decision** — Use a platform-controlled namespace label as membership. Require explicit RBAC authorization for assigning or changing it using a dedicated authorization attribute on namespaces, evaluated on the effective Namespace object before team calls. Use namespace/label indexes for candidate selection and current authoritative membership for the positive authorization decision. For Namespace CREATE/UPDATE, select using the authorized proposed value. Use the existing webhook plugins with a gate-controlled source and shared mutating reinvocation state.
- **Rationale** — Namespace update access alone does not establish team membership authority. An index can narrow search cheaply but stale membership cannot authorize a call. Existing dispatch already handles equivalent resources, selectors, CEL, dry run and reinvocation.
- **Alternatives considered** — A namespace selector delegates coverage to config writers. Separate mutating plugins would need new cross-dispatch reinvocation coordination.
- **Repository basis** — `pkg/kubeapiserver/options/plugins.go`, `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook`, `staging/src/k8s.io/apiserver/pkg/admission/configuration`.

## Destinations and credentials

- **Decision** — Load platform-owned destination and credential grants through namespaced webhook plugin admission configuration, refreshed from an atomically replaced local file. Use explicit canonical HTTPS URL or Service destination identities, including path and port. Grant credential use either through the recorded author’s current Secret get authority or a current team grant. Require destination authorization in both cases. Retain the credential author on metadata-only and pause writes. Read current Secret data per authorized call and authorize each redirect independently before sending.
- **Rationale** — Platform-owned rules support both shared and author-readable credentials. Revision-bound provenance and live authorizer checks address RBAC revocation. Live reads avoid an extra rotation cache. Validate policy updates, fail closed when policy is unavailable or invalid, and require coordinated rollout across serving replicas for revocation. An already transmitted request cannot be recalled.
- **Alternatives considered** — Inherited client manager credentials grant control-plane identity. Caching an authorization decision with a REST client delays revocation. Storing grants on team-authored configurations gives writers control over their own authorization.
- **Repository basis** — `staging/src/k8s.io/apiserver/pkg/util/webhook` and the webhook `request` package.

## Diagnostics and recovery

- **Decision** — Project typed call outcomes into bounded diagnostics before reporting them. Show known safe rejection phrases and a generic rejection reason when free-form upstream text cannot be verified safe. Use a coalesced asynchronous status/event writer with UID and generation checks. Exempt pause-only updates, deletion and status writes on both registration resources from the namespaced source so recovery remains possible even when multiple configurations fail together. Existing platform admission and authorization remain in the chain.
- **Rationale** — Free-form messages can reflect credentials or submitted object data. Coalescing maintains useful last-call status without a storage write for each admission. Exempting feature registration writes also prevents one broken team configuration from blocking recovery of another.
- **Alternatives considered** — Truncation alone leaks content. Synchronous status updates add request latency and can create recursive calls. An exemption limited to the individual failing config can deadlock recovery if multiple failing configs match each other.
- **Repository basis** — `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/{generic,mutating,validating}`, `staging/src/k8s.io/kubectl/pkg/describe`.
