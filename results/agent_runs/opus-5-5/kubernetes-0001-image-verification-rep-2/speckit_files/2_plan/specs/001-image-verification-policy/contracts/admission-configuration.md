# Contract: API Server Configuration (`ImageVerificationConfiguration`)

**Feature**: `001-image-verification-policy` | Covers FR-027, FR-028, FR-030, FR-031, FR-036

Supplied through the existing `--admission-control-config-file` (`apiserver.config.k8s.io/v1 AdmissionConfiguration`) under plugin name `ImageVerificationPolicy`, following the `EventRateLimit` pattern: versioned config types in `plugin/pkg/admission/imageverification/apis/imageverification/{,v1alpha1,validation,install}` with defaulting and validation; generated deep-copy/conversion/defaults via `make update`.

All fields are optional; the plugin works with no config file using the defaults below. The config is read at startup; `defaultTrustRoot.file` and `registryCredentials[].dockerConfigFile` are additionally re-read when they change on disk (file watcher, same mechanism as dynamic serving certs) so rotation does not need a restart.

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: ImageVerificationPolicy
  configuration:
    apiVersion: imageverification.admission.k8s.io/v1alpha1
    kind: ImageVerificationConfiguration
    verificationTimeout: 10s          # FR-023; 1s–30s
    cacheTTL: 5m                      # FR-022; 0 disables positive caching; max 1h
    cacheSize: 10000                  # entries; 0 < n <= 1_000_000
    defaultTrustRoot:                 # FR-018
      file: ""                        # path to Sigstore TrustedRoot JSON; empty => embedded public-good snapshot
    egress:
      allowedInternalCIDRs: []        # FR-027; e.g. ["10.20.0.0/16"] for an air-gapped registry
      allowedTrustRootURLPrefixes: [] # FR-030; e.g. ["https://tuf.helios.internal/"]; empty => namespaced bundles may not use url
      useEnvironmentProxy: false
      registryCABundleFile: ""        # extra PEM roots for registry/trust-root TLS
    registryCredentials:              # FR-028; API-server-owned credentials, host-scoped
    - hosts: ["registry.helios.internal"]
      dockerConfigFile: /etc/kubernetes/image-verification/helios-pull.json
    limits:                           # FR-031
      maxSignaturesPerImage: 32
      maxAttestationsPerImage: 64
      maxReferrers: 128
      maxDocumentBytes: 4194304       # manifests, indexes, signature payloads
      maxAttestationBytes: 16777216   # DSSE envelopes (SBOMs can be large)
      maxRedirects: 5
    concurrency:
      perRequest: 8
      global: 64
```

## Validation rules

| Field | Rule | Error example |
|---|---|---|
| `verificationTimeout` | `1s ≤ d ≤ 30s` | `verificationTimeout: Invalid value: "45s": must be between 1s and 30s (admission webhooks are capped at 30s for the same reason)` |
| `cacheTTL` | `0 ≤ d ≤ 1h` | |
| `egress.allowedInternalCIDRs[i]` | parses as CIDR; `0.0.0.0/0` and `::/0` rejected | `egress.allowedInternalCIDRs[0]: Invalid value: "0.0.0.0/0": would disable internal-destination protection; list specific ranges` |
| `egress.allowedTrustRootURLPrefixes[i]` | `https://host[:port]/path/` — must end in `/` so prefix matching cannot cross host boundaries | `…[0]: Invalid value: "https://tuf.example": must end with "/"` |
| `registryCredentials[i].hosts` | non-empty; each a host[:port] without scheme/path; `*.` leading label wildcard allowed, bare `*` rejected | `registryCredentials[0].hosts[0]: Invalid value: "*": credentials must be associated with specific registry hosts` |
| `registryCredentials[i].dockerConfigFile` | readable at startup; `.dockerconfigjson` or legacy `.dockercfg` format | |
| `limits.*` | `> 0` | |

Startup fails with the field error if the config is invalid (fail fast, consistent with other admission plugins).

## Behavioural contract

- **Credentials (FR-028)**: for image host `H`, candidates are (1) Pod pull-secret and ServiceAccount pull-secret entries whose keyring key matches `H`, (2) `registryCredentials[i]` where `H ∈ hosts`, (3) anonymous. Credentials for `H` are sent only to `H` and to a token realm whose host is `H` or in the same entry's `hosts`. Never sent over plain HTTP.
- **Egress (FR-026, FR-027)**: outbound requests go only to (a) the registry host of an in-scope image being verified, (b) token realms per above, (c) blob-redirect targets returned by (a), (d) `trustedRoot.url` of a referenced bundle. Every dial checks the resolved IP against the blocked ranges (loopback, link-local, unspecified, multicast, RFC 1918, ULA, CGNAT, service CIDR) minus `allowedInternalCIDRs`.
- **Namespaced trust-root URLs (FR-030)**: an `ImageTrustBundle.spec.trustedRoot.url` is fetched only if it has one of `allowedTrustRootURLPrefixes` as a byte prefix. `ClusterImageTrustBundle` URLs are operator-owned and not subject to this list (still subject to egress checks).
- **Limits (FR-031)**: exceeding any limit ⇒ `Unavailable` with reason `LimitExceeded:<name>` ⇒ governed by the policy's failure policy.
