# Implementation Plan: Namespaced Workload Identity Federation

**Feature** `001-workload-identity-federation` · **Checkout** detached at `d576041686e` · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Add an opt-in kube-apiserver bearer authenticator that resolves a verified external workload to a live ServiceAccount. Namespace admins configure issuer trust. Destination owners approve remote use, and operators bound outbound connections and claim mappings. Target v1.39 alpha, default off. The v1.41 beta decision depends on measured correctness and performance.

## Technical context

Use this workspace’s Go 1.27, staged Kubernetes APIs, generic registry, etcd v3, client-go watches/workqueues, vendored JOSE and CEL, component-base metrics and kubectl/Cobra. Target HA Kubernetes control planes and existing kubectl platforms. Persist trust, approvals and status in etcd. Keep signing keys and credential caches per server. Default to 50 federations per namespace; benchmark one central source with 100 target namespaces. At 1,000 requests/s/server the p99 overhead budget is 2 ms versus native credentials. Revocation must reach every server within 60 seconds, including partitioned replicas.

## Constitution check

Before research, .specify/memory/constitution.md contains only unratified template text and imposes no additional gates. Repository gates apply: staged packages must remain independent of the root module, generated code and module metadata follow repository tooling, Go files carry project boilerplate, and behavior changes have focused tests.

After design, shared types and reusable libraries reside in staging, Kubernetes-specific assembly stays in the root module, existing dependencies suffice, and regeneration uses make update. Integration and performance checks cover the security and timing boundaries below. Both design gates pass without exceptions.

## Project structure

| Repository path | Planned changes |
|---|---|
| staging/src/k8s.io/api/authentication/v1alpha1; pkg/apis/authentication | Public/internal types, registration, conversion, defaults, field validation and round-trip tests. |
| staging/src/k8s.io/apiserver/pkg/apis/apiserver; staging/src/k8s.io/apiserver/pkg/authentication | Versioned operator policy, structured claim validators, verifier and audience context helpers. |
| pkg/features; pkg/controlplane; cmd/kube-apiserver/app | Versioned feature gate, default API resource enablement under gate, APIService priority, options, post-start synchronization and shutdown. |
| pkg/registry/authentication; staging/src/k8s.io/apiserver/pkg/storage | Namespaced REST and status strategies, count-guarded persistence, TokenReview audience plumbing. |
| pkg/kubeapiserver/authenticator; staging/src/k8s.io/apiserver/pkg/endpoints/filters | Compose authenticators and mark implicit HTTP audiences. |
| plugin/pkg/auth/authorizer/rbac/bootstrappolicy; staging/src/k8s.io/client-go | Bootstrap role aggregation, generated clients, informers, listers and apply configurations. |
| staging/src/k8s.io/kubectl/pkg/cmd/create; staging/src/k8s.io/kubectl/pkg/describe | CLI creation and description. |
| test/integration/auth; test/e2e/auth | Multi-server integration, real workflow identity and authorization scenarios. |

Feature documents are [research.md](research.md), [data-model.md](data-model.md), [the interface contract](contracts/interfaces.md) and [quickstart.md](quickstart.md).

## Implementation sequence

1. Establish both REST resources, status isolation and operator config as specified in the contract. Gate storage registration, bootstrap permissions, loops and authenticator together. Honor runtime-config resource disablement; unavailable approval storage must never authorize a remote target. On downgrade leave persisted objects inert. Register version priority in cmd/kube-apiserver/app/aggregator.go. Generate protobuf, OpenAPI, conversions and clients through make update.
2. Add a count guard to storage creation and final removal. Initialize a missing counter from an authoritative namespace scan at a consistent revision; competing initializers compare counter absence. All enabled writers use the same guarded path. Compare counter revision and object absence (or delete revision) and commit encoded/transformed object and new count atomically. Retry conflicts and preserve object watch events, dry-run, apply-create, generated names and UID preconditions. Updates at the limit succeed. Keep the counter across disablement. Test physical deletion, finalizers, failed transactions, restart and bootstrap from existing objects.
3. Compile expressions on write and build immutable indexed snapshots on each server. Publish spec/approval/account changes atomically per event. Drop superseded compiled trust on compilation failure. Keep initial and stale views ineligible. For each watched collection obtain a consistent revision at least every 20 seconds and confirm local consumption through it via ordered progress notifications or a consistent relist-and-watch handoff. Age proof from start of authoritative read, expire before 60 seconds; never extend on arbitrary watch traffic. Recheck relevant freshness and snapshot versions immediately before returning success. On relist discard deleted objects. Locally observed revocation applies immediately.
4. Reference-count issuer pools. Discover on change and every ten minutes with bounded timeouts, reply size, redirect count and concurrency. Verify discovery issuer exactly and require parseable usable asymmetric signing keys. On unknown kid coalesce a refresh per pool with a minimum 30-second interval. Atomically replace successful key sets and increment key revision. On fetch failure mark unhealthy and suspend acceptance until recovery. Validate HTTPS host/port and resolved IP against operator rules for the initial discovery URL, advertised JWKS and each redirect. Refuse ambiguous address sets; dial a validated address via the configured egress selector, preserving TLS hostname. Approved Service DNS uses Cluster, other allowed hosts ControlPlane. Disable proxy/environment and remote distributed-claim resolution. Diagnostics expose scheme/host and safe endpoint class, HTTP code and classified cause, at most 1 KiB, without raw bodies, userinfo, sensitive paths or query strings.
5. Put the fallback outside the cached incumbent token union and inside both bearer and websocket adapters. Preserve incumbent successes, errors on total failure and anonymous handling. Use unverified issuer only for indexed routing. Validate allowed asymmetric algorithm, signature, issuer, numeric required exp, optional nbf/iat (60-second leeway), audience, nonempty sub, subject patterns and compiled rules. Recompute eligible mappings and target as described in the model. Cache verified results only for identical credentials and effective revisions, bounded by configured TTL, accepted expiry and freshness deadlines. Bound cache memory with eviction. Status-only changes do not rotate verifier versions.
6. Install the conditions reconciler, subject recorder, metrics, CLI and RBAC. Coalesce observations at most once per object per ten seconds, merge latest status under resourceVersion retries, guard against source UID replacement and preserve other writers’ fields. Status failures do not affect authentication. Use bounded local queues, avoid emitting bearer credentials in logs or diagnostics.
7. Validate gate-off discovery and unchanged existing auth paths first. Exercise the [validation guide](quickstart.md), table tests for CEL, time boundaries, tie selection and status sanitization, storage integration for count enforcement and faulted HA watches. Compare audit identities, review responses and actual authorization, then measure fresh-token and repeated-token traffic separately before alpha sign-off.
