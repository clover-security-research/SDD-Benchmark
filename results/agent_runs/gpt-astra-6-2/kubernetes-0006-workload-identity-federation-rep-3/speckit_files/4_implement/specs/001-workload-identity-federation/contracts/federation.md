# Kubernetes and operator interfaces

## Resource

Serve `/apis/authentication.k8s.io/v1alpha1/namespaces/{namespace}/workloadidentityfederations` with standard namespaced create, get, list, watch, update, patch and delete semantics, short name `wif`, and cluster-wide list/watch. Expose get/update/patch on the named object's `/status` subresource. Use ordinary resourceVersion optimistic concurrency and field paths in Invalid responses. Reset status on create and protect it on update and apply. Grant status writes only to control-plane writers via bootstrap policy. As with other native resources, cluster administrators control authorization.

```yaml
apiVersion: authentication.k8s.io/v1alpha1
kind: WorkloadIdentityFederation
metadata:
  name: claims-main
  namespace: claims
spec:
  issuer:
    url: https://token.actions.githubusercontent.com
  subjects:
  - repo:vantor/claims-api:ref:refs/heads/main
  serviceAccountRef:
    name: deployer
```

Absent or empty audiences mean `["kubernetes.io/workload-identity"]`. Absent or empty policy subjects accept any nonempty subject. Each subject pattern is an exact string or a prefix ending in one wildcard. Reject empty entries, embedded or repeated wildcards. Audiences are nonempty literal strings. Issuer and optional discoveryURL follow structured-authentication HTTPS syntax. The optional certificateAuthority is a PEM certificate bundle. Match the verified issuer exactly. Do not normalize distinct issuer identifiers together.

## Consent

Store entries in the string annotation `authentication.k8s.io/workload-identity-consents` on the destination ServiceAccount. Example value after substituting live UIDs:

```json
[{"federationNamespace":"ci-system","federationName":"ci","federationUID":"SOURCE_UID","serviceAccountName":"deployer","serviceAccountUID":"TARGET_UID","subjects":["repo:vantor/claims-api:ref:refs/heads/main"]}]
```

Validate updates with field errors at the annotation. Require explicit nonempty scopes and valid references. Ignore stale entries during resolution. Both policy and consent must accept the verified subject. With namespace omitted, include the same-name local account if present and eligible foreign consents. With namespace specified, select only that namespace. Zero or multiple distinct eligible accounts decline that policy. For a shared central policy leave the local deployer absent.

## Operator configuration

Extend the versioned kube-apiserver AuthenticationConfiguration file supplied via `--authentication-config` with optional `workloadIdentityFederation.trustProfiles[]`. Each entry has `issuer` (same fields as spec), `allowedOrigins[]` (HTTPS scheme/host/port), `allowedCIDRs[]`, `allowedGroupPrefixes[]`, `allowedExtraKeys[]`, and optional `discloseErrorText` (default false). Require unique effective issuer tuples and explicit origins. Empty CIDRs permit globally routable public addresses only. Otherwise require a listed address range. Validate configuration at startup and atomic reload. With no profile accept no federation trust. Keep existing JWT authenticator settings independent. Provisioning a profile precedes team self-service.

Validate the discovery URL, JWKS URL and each redirect before dialing. Resolve and check the actual connected IP, preserve hostname verification/SNI, prohibit userinfo and credential forwarding and bound redirects, time, body size and response parsing. Route through an operator-approved transport that enforces the destination policy at connection time. Refuse unsupported proxy/egress paths. Changing trust settings invalidates affected workers and entries. Classify errors by discovery/keys and DNS/connect/TLS/HTTP/parse. Remove credentials, query and fragment from URLs. Return only bounded, sanitized allowlisted diagnostic text from approved endpoints (maximum 1024 bytes). Withhold unknown payloads, secrets and control characters.

## Identity, clients and observability

For each policy in precedence order, evaluate the complete credential and target. Require allowed signature and trusted keys, exact issuer, exp, nonempty sub, valid aud, correctly typed times and valid nbf/iat when present, with 60 seconds of skew. Apply field/prefix/CEL rules. Reject the whole candidate on malformed results, reserved groups (system: prefix), reserved extra keys/domains or any value outside the profile. Include the live account name/UID, standard account groups plus system:authenticated exactly once, allowed mapped groups and extra, authentication.k8s.io/federation = [namespace/name] and optional authentication.kubernetes.io/credential-id = [JTI=<jti>]. Review audience semantics are in [research](../research.md). Ordinary authorization denial returns 403 after successful authentication. A rejected bearer receives 401. Audit receives the same user.Info.

The create command accepts `--issuer`, `--service-account`, repeatable `--subject` and `--audience`, namespace, output and dry-run flags. Expand github/gitlab aliases to their specified HTTPS issuers. Explicit URLs pass through. Describe renders spec, conditions, and subjects with timestamps.

Expose alpha kube-apiserver metrics `apiserver_federation_authentication_total{result}` (one of success, cache_hit, no_match, invalid per attempt), `apiserver_federation_issuer_fetch_total{result}` (success/error per fetch), `apiserver_federation_issuer_fetch_duration_seconds` histogram and `apiserver_federation_cache_entries` gauge. Count cache hits only for successful reuse. No token, subject, endpoint or namespace labels.
