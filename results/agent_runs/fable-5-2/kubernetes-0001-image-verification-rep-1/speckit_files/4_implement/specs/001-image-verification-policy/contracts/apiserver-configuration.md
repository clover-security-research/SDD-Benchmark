# Contract: kube-apiserver configuration

## Feature gate

`ImageVerificationPolicy` — Alpha, default `false`, since 1.38. Off: the `policy.k8s.io/v1alpha1` resources are not served, flags are accepted but unused, the admission plugin returns immediately.

## Enabling

```text
--feature-gates=ImageVerificationPolicy=true
--runtime-config=policy.k8s.io/v1alpha1=true
```

The admission plugin `ImageVerificationPolicy` is in the default-enabled set (like `ValidatingAdmissionPolicy`); it can be turned off with `--disable-admission-plugins=ImageVerificationPolicy`.

## Flags

| Flag | Default | Validation | Meaning |
|---|---|---|---|
| `--image-verification-timeout` | `10s` | `> 0`, `≤ 30s` | Upper bound for verifying one image under one policy/binding. |
| `--image-verification-cache-ttl` | `5m` | `≥ 0`, `≤ 1h`; `0` disables caching | Lifetime of cached definitive decisions. |
| `--image-verification-default-trust-root` | `sigstore-public` | must resolve at startup or name a `ClusterImageTrustBundle` | Trust root for keyless policies without `trustRootRef`. Resolution order: named root in the plugin configuration → built-in `sigstore-public` → `ClusterImageTrustBundle` of that name. |

If the default trust root names a `ClusterImageTrustBundle` that does not exist (or has no `trustRoot`) at evaluation time, keyless verification under policies relying on it fails definitively.

## Plugin configuration file

Supplied through the existing `--admission-control-config-file` mechanism:

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: ImageVerificationPolicy
  path: image-verification.yaml
```

```yaml
apiVersion: imageverification.admission.k8s.io/v1alpha1
kind: ImageVerificationConfiguration

# Destinations exempted from the default refusal of loopback, link-local,
# private, CGNAT, ULA and service-CIDR addresses. Checked against the IP
# actually connected to.
allowedDestinations:
  cidrs: ["10.20.0.0/16"]

# Extra CAs for registries (PEM bundle file). System roots are always used.
additionalTrustedCAFile: /etc/kubernetes/image-verification/ca.pem

# Registry credentials used after Pod and ServiceAccount pull secrets.
# Docker config.json format.
registryCredentialsFile: /etc/kubernetes/image-verification/config.json

# Token realms that may receive credentials for a registry host when the
# realm host differs from the registry host.
tokenRealms:
- registryHost: registry.helios.internal
  realmHost: auth.helios.internal

# Named trust roots (also the way to override the built-in sigstore-public).
trustRoots:
- name: helios
  certificateAuthoritiesFile: /etc/kubernetes/image-verification/fulcio.pem
  transparencyLogKeysFile: /etc/kubernetes/image-verification/rekor.pub

# Control-plane namespaces are exempt by default; list the ones to evaluate.
evaluatedSystemNamespaces: ["kube-system"]

# All optional; values shown are the defaults.
limits:
  requestDeadline: 25s
  maxManifestBytes: 4194304
  maxSignatureBytes: 65536
  maxAttestationBytes: 4194304
  maxSignaturesPerImage: 20
  maxAttestationsPerImage: 50
  maxReferrers: 100
  maxConcurrentVerifications: 32
  maxConcurrentVerificationsPerRequest: 4
  cacheSize: 8192
```

The file is read once at startup with strict decoding; an unknown field, an unreadable referenced file or an out-of-range value prevents the API server from starting, with a message naming the field.

## Outbound network behaviour

| Property | Behaviour |
|---|---|
| Destinations | Registry hosts of in-scope images, their permitted token realms, and redirect targets — nothing else. No trust-endpoint traffic in Alpha. |
| Refused by default | Loopback, link-local/metadata, unspecified, multicast, RFC 1918, `100.64.0.0/10`, IPv6 ULA, service CIDRs. Refusal is a definitive verification failure. |
| Transport | `https` only, TLS ≥ 1.2, certificate verification always on. |
| Proxies | Environment proxy variables are ignored. |
| Redirects | ≤ 5, `https` only, credentials dropped on host change, guard re-applied. |
| Credentials | Sent only to the host they are scoped to (and a permitted realm for that host). |

## Metrics (stability: ALPHA)

| Name | Type | Labels |
|---|---|---|
| `imageverification_decisions_total` | counter | `policy`, `action` (`enforce`\|`warn`\|`audit`), `result` (`allow`\|`deny`\|`failopen`) |
| `imageverification_failopen_total` | counter | `policy` |
| `imageverification_cache_hits_total` | counter | — |
| `imageverification_cache_misses_total` | counter | — |
| `imageverification_verify_duration_seconds` | histogram | `result` (`pass`\|`fail`\|`unavailable`) |
| `imageverification_exempted_total` | counter | — |
