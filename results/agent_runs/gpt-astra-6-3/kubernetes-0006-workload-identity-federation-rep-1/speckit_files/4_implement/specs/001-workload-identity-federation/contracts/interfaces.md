# Alpha interface contracts

## REST and authorization

Under /apis/authentication.k8s.io/v1alpha1/namespaces/{namespace}/ serve workloadidentityfederations (short name wif) and workloadidentityfederationdelegations with standard discovery, collection create/list/watch, named get/update/patch/delete and all-namespace list/watch. See [schemas](../data-model.md). Only WIF has /status (get/update/patch). Strip status on create, preserve it on ordinary updates, freeze spec and metadata on status writes. Only the control plane receives status writes by default.

Grant aggregate admin create/update/patch/delete and aggregate view get/list/watch on WIF, inherited by edit and admin. Give admin delegation management including reads. Check named core serviceaccounts impersonate in target namespace for delegation writes and local WIF creation or modification. Cross-namespace WIF writes and use require matching live delegation. Allow removal even after authority loss for authorized deleters. Return Forbidden for insufficient authority or capacity (include namespace and numeric limit), Invalid with field paths for bad configuration, AlreadyExists for duplicates. Preserve normal conflict, admission and audit handling.

## Operator configuration

Enable WorkloadIdentityFederation=true on all servers. Default off. Require identical settings across replicas. Proposed flags follow kube-apiserver authentication options.

| Flag | Contract |
|---|---|
| --workload-identity-federation-max-per-namespace | Positive integer, default 50. Lowering blocks new creates at or above limit. |
| --workload-identity-federation-cache-ttl | Nonnegative Go duration, default 15m, zero disables result caching. |
| --workload-identity-federation-policy-file | Optional startup YAML. Invalid fields fail startup with indexed paths. |

Proposed file shape (illustrative private destination and mapping approval)

```yaml
destinations:
- host: issuer.build.svc
  port: 443
  cidrs: ["10.96.1.2/32"]
approvals:
- issuer:
    url: https://ci.example.org
  claimMappings:
    groups:
      claim: teams
      prefix: "ci:"
  groupPrefixes: ["ci:"]
  extraKeys: []
```

Absent file permits public HTTPS only and no mappings. Require exact issuer trust tuple and mapping configuration match plus nonempty permitted group prefixes and exact extra key membership for emitted values. Deny system: groups, reserved authentication domains, identity and provenance overrides regardless of approval. Reject unapproved mappings on write and disqualify at runtime.

## Credentials and consumers

Bearer and websocket token paths share fallback. Explicit TokenReview audiences require nonempty intersection of requested, token and effective policy sets and return that intersection. Ordinary requests and omitted review audiences require token/policy overlap and report local API scope. Failed federation supplies no identity.

Return system:serviceaccount:<namespace>:<name>, current UID, system:serviceaccounts, system:serviceaccounts:<namespace>, system:authenticated once each and approved groups. Extra values are string arrays. Include authentication.k8s.io/federation with source namespace/name and authentication.kubernetes.io/credential-id with JTI=<jti> only when present. Preserve through SelfSubjectReview, whoami, TokenReview and audit user info.

## CLI and metrics

kubectl create workloadidentityfederation NAME --issuer URL --service-account [NAMESPACE/]NAME accepts alias wif, repeated --subject and --audience, standard namespace, output and dry-run options. Expand github to https://token.actions.githubusercontent.com and gitlab to https://gitlab.com before serialization. Describe prints effective settings, CA presence, both conditions and recent subjects with timestamps.

Register alpha metrics under apiserver_workload_identity_federation_ with component-base. authentication_total{result} counts one of success, cache_hit, no_match or invalid per fallback. issuer_fetch_total and issuer_fetch_duration_seconds histogram use stage (discovery or jwks) and result (success or error). cache_entries gauge counts live results. No dynamic labels.
