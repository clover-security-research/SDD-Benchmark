# Contract: WorkloadIdentityFederation

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

This project exposes an API resource, an authentication behavior, kube-apiserver flags, and `kubectl` commands. Each is described below.

## 1. API resource

- **Group/version**: `authentication.k8s.io/v1alpha1`
- **Kind**: `WorkloadIdentityFederation`, resource `workloadidentityfederations`, short name `wif`
- **Scope**: namespaced
- **Feature gate**: `WorkloadIdentityFederation` (alpha, default off). With the gate off, the resource is not served (FR-001, FR-030).
- **Verbs**: `create`, `get`, `list`, `watch`, `update`, `patch`, `delete`. The `status` subresource is served and written only by the server.

```yaml
apiVersion: authentication.k8s.io/v1alpha1
kind: WorkloadIdentityFederation
metadata:
  name: main-deploy
  namespace: claims-api
spec:
  issuer:
    url: https://token.actions.githubusercontent.com
  audiences:
    - kubernetes.io/workload-identity
  subjects:
    - repo:vantor/claims-api:ref:refs/heads/main
  serviceAccountRef:
    name: deployer
  claimMappings:
    groups:
      claim: groups
      prefix: "oidc:"
status:
  conditions: []
  recentSubjects: []
```

The field semantics are in [data-model.md](../data-model.md). Field names mirror the authentication configuration where the spec says "same meaning" (issuer, claim mappings, claim validation rules), so existing entries can be moved over unchanged (Assumptions).

### Validation errors

Each rejection names the field and the problem. Examples of the required form:

- `spec.issuer.url: must use https, got "http://..."`
- `spec.subjects[1]: "*" is allowed only as the last character, got "repo:*/x"`
- `spec.claimMappings.username: username mapping is not supported on WorkloadIdentityFederation`
- `spec.claimValidationRules[0].expression: compile error at 1:14: undeclared reference to "claims"`
- Limit: `namespace "claims-api" already has 50 WorkloadIdentityFederations; the limit is set by --authentication-federation-max-per-namespace on kube-apiserver`

## 2. Status

| Condition | Reason values | Message |
|---|---|---|
| `IssuerReady` | `Discovered`, `FetchFailed`, `ParseFailed`, `TLSError` | Per FR-021. |
| `ServiceAccountFound` | `Found`, `NotFound`, `NotPermitted` | `NotFound` names the grace period state. `NotPermitted` names the consent annotation. |

`status.recentSubjects` holds up to 20 entries, each `{subject, lastSeen}`.

## 3. Cross-namespace consent

The target ServiceAccount opts in with an annotation:

```yaml
metadata:
  annotations:
    authentication.k8s.io/allowed-federation-namespaces: "ci-system,platform-ci"
```

Value: comma-separated namespace names. Whitespace around entries is trimmed. Empty entries are ignored.

## 4. Authentication behavior

Order and checks (FR-009 to FR-015):

1. Operator-configured authenticators run first. Their result, including their cache, is unchanged.
2. Only if none accepted the token, and the token's unverified `iss` matches at least one federation's issuer, the federation authenticator runs.
3. Federations are tried in creation order. Each runs: signature against the issuer's keys; `exp`, `nbf`, `iat` with 60 seconds of tolerance; audience match; subject match; claim validation rules; then identity derivation.
4. The first federation whose checks all pass authenticates. If all fail, the aggregated error is returned. Its message names the federation that was closest to matching (the issuer matched, and the audience or subject did not).

Identity (see data-model.md, "Derived identity"). A federated token presented to the bound ServiceAccount token authenticator is rejected because the signature is not the cluster's (FR-014).

Failure HTTP status: `401 Unauthorized` for every rejection (User Story 1).

## 5. kube-apiserver flags

| Flag | Default | Meaning |
|---|---|---|
| `--authentication-federation-max-per-namespace` | `50` | Maximum federations per namespace. Enforced at create. |
| `--authentication-federation-cache-ttl` | `15m` | Lifetime of verified-identity cache entries. `0` disables the cache. |
| `--authentication-federation-serviceaccount-grace-period` | `24h` | How long a missing ServiceAccount keeps authenticating. `0` disables the grace period (FR-019). |

Flags are added in `pkg/kubeapiserver/options/authentication.go` and documented in the generated kube-apiserver reference.

## 6. Metrics

| Name | Type | Labels |
|---|---|---|
| `apiserver_authentication_workload_identity_federation_attempts_total` | counter | `result` = `success`, `cache_hit`, `no_match`, `invalid` (FR-028) |
| `apiserver_authentication_workload_identity_federation_issuer_fetches_total` | counter | `result` |
| `apiserver_authentication_workload_identity_federation_issuer_fetch_duration_seconds` | histogram | `result` |
| `apiserver_authentication_workload_identity_federation_cached_identities` | gauge | none |

Names follow the existing `apiserver_authentication_*` family in the OIDC metrics.

## 7. Audit

- Create, update, patch and delete of a federation appear as ordinary API writes (FR-029).
- A federated request is audited with `user.username` = `system:serviceaccount:<ns>:<name>`, `user.uid` = the ServiceAccount UID, and `user.extra["authentication.kubernetes.io/workload-identity-federation"] = ["<ns>/<name>"]` (FR-029, User Story 6).

## 8. RBAC

| ClusterRole | Verbs | Source label |
|---|---|---|
| `admin` (via aggregation) | `create`, `update`, `patch`, `delete`, `get`, `list`, `watch` | `aggregate-to-admin` (write rules), `aggregate-to-view` (read rules, via `edit`'s label) |
| `edit` | `get`, `list`, `watch` | `aggregate-to-view` |
| `view` | `get`, `list`, `watch` | `aggregate-to-view` |

No other role gains these verbs (FR-026). Creating a federation does not change who may create ServiceAccounts or RoleBindings (FR-027).

## 9. kubectl

```text
kubectl create workloadidentityfederation NAME \
  --issuer-url URL | --issuer github | --issuer gitlab \
  --audience AUD (repeatable) \
  --subject SUBJECT (repeatable; exact or prefix ending in *) \
  --service-account NAME [--service-account-namespace NS] \
  [--discovery-url URL] [--ca-file PATH] \
  [--groups-claim CLAIM --groups-prefix PREFIX]
```

- `--issuer github` sets `https://token.actions.githubusercontent.com`. `--issuer gitlab` sets `https://gitlab.com`.
- The command does not build subjects from repository or branch names (Assumptions, PRD question 1).
- `kubectl describe wif NAME` prints the spec, the conditions, and the recent subjects (FR-025).
- `kubectl auth whoami` prints the federation in extra data when a federated token is in use (FR-025). No code change is needed there; a test covers the output.

## 10. Compatibility

- Alpha. No conversion is required beyond the single served version.
- Downgrade: stored objects are ignored and federated tokens stop authenticating. Bound ServiceAccount tokens and operator authenticators are unaffected (FR-030, Assumptions).
