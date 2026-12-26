# Implementation Plan: Namespaced Workload Identity Federation

**Branch**: `001-workload-identity-federation` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-workload-identity-federation/spec.md`

## Summary

Namespace admins create a `WorkloadIdentityFederation` (WIF) to let tokens from an external OIDC issuer act as one ServiceAccount. kube-apiserver gains four pieces:

1. A stored, namespaced API in `authentication.k8s.io/v1alpha1`, plus a consent field on `ServiceAccount`.
2. A token authenticator that runs after, and outside the cache of, every operator-configured token authenticator. It uses informer-backed state and fully verifies every token on every request.
3. An issuer key store with its own hardened HTTP fetcher. Fetching is never done on the request path.
4. A reloadable operator policy file, and a status controller.

The existing `oidc` authenticator is **not** instantiated per federation. Its trust model assumes a cluster admin wrote the config: it reads unbounded bodies, echoes them in errors, follows distributed claims to arbitrary URLs, and does not apply the required clock rules. We reuse its CEL compiler, issuer validation and algorithm list ([research R1](./research.md#r1-verifier-reuse-parts-of-the-oidc-package-not-the-authenticator)).

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`)

**Primary Dependencies**: all already vendored: `go-jose/v4` (JWS/JWKS), `cel-go` through `k8s.io/apiserver/pkg/authentication/cel`, `client-go` informers and leader election, `golang.org/x/time/rate`. No new dependency.

**Storage**: etcd through the generic registry, `/registry/workloadidentityfederations/<namespace>/<name>`, stored as `v1alpha1`. Issuer keys are held in memory per API server. Operator policy is a local file.

**Testing**: `go test` through `make test`, `make test-integration`, e2e under `test/e2e/auth`, Go benchmarks for SC-003

**Target Platform**: kube-apiserver on Linux; `kubectl` on all supported platforms

**Project Type**: Kubernetes API, in-process API server components, and CLI

**Performance Goals**: at most 2 ms added at p99 at 1,000 federated requests/s per API server, with distinct tokens (SC-003). Early measurement of the existing verifier: about 0.2 ms (RS256) and 0.26 ms (ES256) mean per new token, including two CEL rules and one CEL mapping. This is not a p99 under load; see [R12](./research.md#r12-performance).

**Constraints**: revocation within 60 s on every API server; no outbound I/O on the request path; no effect on readiness; no behaviour change with the gate off; tenant-supplied URLs, keys, CEL and tokens are hostile input

**Scale/Scope**: 50 federations per namespace by default; design target 10,000 federations and 1,000 distinct issuer trusts per cluster

**Prerequisite**: the tree is at `DefaultKubeBinaryVersion = "1.38"`. A gate and API introduced in 1.39 cannot be enabled until it is 1.39. Rebase onto the upstream bump. If it has not landed, carry the bump as a separate first commit and drop it on rebase ([R14](./research.md#r14-version-and-enablement)).

No NEEDS CLARIFICATION items remain; decisions are in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template and sets no gates. The binding rules are those in `AGENTS.md`.

| Gate | Before research | After design |
|------|------|------|
| Generated files only changed by generators | PASS | PASS. Types and tags are hand-written; `make update` produces the rest. |
| `go.mod`/`go.work` not edited by hand | PASS | PASS. No dependency change. |
| `k8s.io/*` sources live in staging; staging never imports `k8s.io/kubernetes` | PASS | PASS. API types, config types, CEL helpers and kubectl code are in staging; the authenticator is in-tree. |
| License header on every `.go` file | PASS | PASS |
| Focused, reviewable changes | PASS | PASS. Delivered as the commit series under [Delivery order](#delivery-order). |
| Relevant tests, no coverage padding | PASS | PASS. Tests map to requirements in [Test strategy](#test-strategy). |
| Lowercase package names matching directories | PASS | PASS. `federation`, `issuer`, `workloadidentityfederation`. |
| Comments say why; errors are actionable | PASS | PASS. User-visible messages are fixed in the contracts. |
| PR discloses AI use; commits carry no `@mentions`, `fixes #` or `Co-authored-by:` | PASS | PASS. Applies when commits and the PR are made. |

No violations, so Complexity Tracking is omitted.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity-federation/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md              # WIF resource, ServiceAccount field, conditions, RBAC
│   ├── authentication.md   # decision procedure, identity, audit, metrics
│   ├── operator-config.md  # flag, policy file, destination rules
│   └── kubectl.md          # create, get, describe, whoami
└── tasks.md                # created by /speckit-tasks
```

### Source Code (repository root)

```text
staging/src/k8s.io/
├── api/authentication/v1alpha1/types.go, register.go        # WIF types (new)
├── api/core/v1/types.go                                     # ServiceAccount.allowedFederations (new field)
├── apiserver/pkg/apis/apiserver/{types.go,register.go,v1alpha1/,validation/,load/}
│                                                            # WorkloadIdentityFederationConfiguration (new kind)
├── apiserver/pkg/authentication/cel/                        # claim-value helpers moved from oidc and exported
├── apiserver/plugin/pkg/authenticator/token/oidc/oidc.go    # use the moved helpers; no behaviour change
└── kubectl/pkg/{cmd/create/,describe/}                      # create command, describer

pkg/
├── apis/authentication/{types.go,register.go,v1alpha1/,validation/,fuzzer/}
├── apis/core/{types.go,validation/}                         # consent field
├── features/kube_features.go                                # WorkloadIdentityFederation gate
├── serviceaccount/federation/                               # shared pure rules (new)
│   ├── policy.go                                            #   policy snapshot, file reload, reserved credentials
│   ├── audience.go  consent.go  approval.go  trust.go
├── registry/authentication/workloadidentityfederation/      # strategy.go, storage/ (new)
├── registry/authentication/rest/storage_authentication.go   # serve v1alpha1
├── registry/core/serviceaccount/strategy.go                 # drop consent field when gate is off
├── kubeapiserver/authenticator/config.go                    # place authenticator in the chain
├── kubeapiserver/options/authentication.go                  # flag, wiring
├── kubeapiserver/default_storage_factory_builder.go         # store as v1alpha1
├── controlplane/{instance.go,apiserver/{config,server,apis}.go,apiserver/options/}
├── controlplane/controller/workloadidentityfederation/      # status controller (new)
└── printers/internalversion/printers.go

plugin/pkg/auth/
├── authenticator/token/federation/                          # beside the existing "bootstrap" authenticator (new)
│   ├── authenticator.go  index.go  claims.go  subjects.go  metrics.go
│   └── issuer/                                              # store.go, fetcher.go, destination.go, errors.go
└── authorizer/rbac/bootstrappolicy/{policy.go,testdata/}

test/
├── integration/auth/federation_test.go                      # end to end, revocation, SSRF, policy reload
├── integration/etcd/data.go
└── e2e/auth/workload_identity_federation.go
```

**Structure Decision**: Object-backed token authenticators already live in `plugin/pkg/auth/authenticator/token/` (`bootstrap`), so this one goes there. `pkg/serviceaccount/federation` holds the rules needed by both the write path and the authentication path, so the two cannot drift apart.

## Design Overview

```text
bearer token
  └─ union
      ├─ tokencache( static file, ServiceAccount, bootstrap, operator JWT, webhook )   unchanged
      └─ federation authenticator                                                      outside that cache
            index (iss, aud) ─ keys (memory) ─ checks ─ SA lister ─ exactly one? ─ identity
                 ▲                 ▲                        ▲
           WIF informer     issuer fetcher (async)     ServiceAccount informer
                 ▲                 ▲
                 └── policy snapshot (file, atomic) ──┘
```

| Topic | Decision | Requirements |
|---|---|---|
| Chain position | Last, after all operator authenticators, and outside the shared token cache. That cache would replay a success after expiry or revocation. | FR-012, FR-015, FR-016 |
| Reuse of results | None. Each request is verified in full. The measured cost does not justify a cache. | FR-013 to FR-015 |
| Operator ownership | Before verification, refuse any token whose issuer and one of its audiences belong to a live operator JWT authenticator, or whose issuer is the cluster's own. | FR-002, FR-012 |
| Ambiguity | Evaluate every candidate completely, then count the ones that pass. | FR-011 |
| ServiceAccount lookup | Lister only, with no live-read fallback, so bad tokens cannot generate API reads. | FR-017 |
| Consent | New typed field `allowedFederations` on `ServiceAccount`, read from the informer on every request. | FR-020, FR-021 |
| Policy | Separate file, so an unhealthy operator issuer cannot delay an approval's withdrawal. | FR-016, FR-025, FR-043 |
| Policy violations after a write | The federation fails closed as a whole; it never authenticates with fewer groups than configured. | FR-025 |
| Unknown key ID | Reject now, refresh in the background. | FR-026, FR-032 |
| Status | One leader-elected writer for conditions; every API server merges its own recent subjects. All writes on a server share one per-federation limiter. | FR-034, FR-036 |

The full decision procedure is in [contracts/authentication.md](./contracts/authentication.md). Destination rules are in [contracts/operator-config.md](./contracts/operator-config.md#destination-rules).

### Wiring

- The policy store is built when options are completed, as `ServiceAccountIssuer` is today. The same instance goes to `Authentication.ApplyTo` and to `controlplane.Config.Extra`, which passes it to the REST storage in both `instance.go` and `apiserver/apis.go`.
- The live operator issuers and audiences are stored in the same atomic pointer as the operator JWT authenticator, so both change in one step on reload.
- Federation is active only if the gate is on **and** `authentication.k8s.io/v1alpha1` is served. If only the gate is on (as with `AllAlpha`), the server logs a warning and creates no informer. An informer on an unserved API would keep `/readyz/informer-sync` failing forever.
- `authenticator.Config.New` must create the bearer-token and WebSocket authenticators even when federation is the only token authenticator.
- Fetch loops and the status controller start from a post-start hook. Neither has a readiness check.

### Revocation budget (60 s)

| Change | Path | Expected delay |
|---|---|---|
| WIF or ServiceAccount deleted or changed, consent withdrawn | local informer event; checked on every request | below 1 s |
| Approval, audience or destination withdrawn | file notification, with a 10 s poll as fallback, then atomic snapshot swap | at most 10 s after the file changes |
| Destination withdrawn after keys were fetched | keys unusable until fetched again under the new policy | same as above |

`TokenReview` clients such as kubelets keep their own result cache. FR-016 covers API servers only; the documentation must state this.

## Test strategy

| Area | Level | Must prove |
|---|---|---|
| Token checks | unit, table and fuzz | Forged signature straight after a valid token, `alg: none`/HMAC, wrong key type, missing `exp`/`iat`/`sub`, skew limits at 60 s, several audiences, duplicate claims, oversized token (FR-013, FR-014, SC-004) |
| Selection | unit | Zero, one and two matches; an unconsented federation does not create ambiguity; creation order is irrelevant (FR-011) |
| Mappings | unit | Prefix `sys` with claim value `tem:masters` fails; `_claim_names` never causes a request; reserved extra keys refused (FR-019, FR-022 to FR-024) |
| Destinations | unit with fake resolver and dialer | IPv4-mapped and NAT64 forms, metadata addresses, DNS answers changing between hops, redirects to `http`, proxy and egress paths, public control-plane address (FR-027 to FR-031, SC-006) |
| Fetch errors | unit | Every category in FR-034; a canary string placed in the body, headers, certificate and redirect path never appears in errors, status or logs (FR-035) |
| Tenant isolation | unit | A namespace with 50 hanging issuers does not delay another's fetch (FR-032) |
| Validation and strategy | unit | Every rule in [data-model.md](./data-model.md), including updates after policy changes |
| End to end | integration, two API servers | All story scenarios, revocation timing per path, API disabled with gate on, gate off, `TokenReview` parity, audit annotations (FR-016, FR-040, FR-041, SC-010) |
| Roles | unit golden files, integration | `admin` writes, `edit`/`view` only read, nobody writes status; a one-namespace admin gains nothing elsewhere (FR-039, SC-005) |
| Performance | benchmark and load test | p99 of the full path with 10,000 federations at 1,000 requests/s with distinct tokens (SC-003) |

Integration tests serve the test issuer on a non-loopback host address and permit it by CIDR. This avoids adding a production bypass for loopback.

## Delivery order

Each step compiles, passes `make verify`, and keeps the feature off by default. Steps 2 to 7 are one release unit: no released version may contain authentication without consent and policy enforcement.

1. Version prerequisite, if still needed.
2. Feature gate, API types, `ServiceAccount` field, validation, generated code.
3. Operator policy kind, flag, loading and reload; `pkg/serviceaccount/federation`.
4. Registry storage, namespace limit, default roles, printers.
5. Issuer store and fetcher, with destination and redaction tests.
6. CEL helper move (no behaviour change), then the authenticator, with the SC-003 benchmark.
7. Chain wiring, `TokenReview`, audit, metrics, integration tests.
8. Status controller and recent subjects.
9. `kubectl create` and `describe`.
10. e2e tests, release note, user documentation input.

Each PR needs SIG Auth and API review and must disclose AI use. The human author is responsible for all submitted changes; see `CONTRIBUTING.md`.

## Open items for reviewers

None of these block task generation.

- The ten departures from the PRD listed in the spec need SIG Auth confirmation.
- `ServiceAccount.allowedFederations` adds a field to a GA type and needs API review.
- FR-042 asks for a metric on reused results. This design reuses none, so there is nothing to count. If a later benchmark justifies reuse, only the signature check may be reused and the metric must ship with it.
- On networks that need an HTTP proxy, operators must list each issuer host, including public ones (a consequence of FR-030).
