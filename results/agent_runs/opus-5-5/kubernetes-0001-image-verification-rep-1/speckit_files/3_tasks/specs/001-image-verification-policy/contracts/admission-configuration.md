# Contract: Admission plugin configuration (`ImageVerificationPolicy`)

Covers FR-032. Supplied through the existing `--admission-control-config-file`; no new kube-apiserver flags (research
R-14). Loaded once at startup; invalid configuration fails kube-apiserver startup with field-specific errors.

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: ImageVerificationPolicy
  configuration:
    apiVersion: imageverification.admission.k8s.io/v1alpha1
    kind: ImageVerificationConfiguration
    verificationTimeout: 10s          # per admission request, all images (FR-025). 1s..30s
    cacheTTL: 5m                      # FR-023. 0 disables caching. ≤ 1h
    cacheMaxEntries: 10000            # LRU bound. 0..1e6
    defaultTrustRoot: sigstore-public # or name of a ClusterImageVerificationTrust
    maxInScopeImagesPerPod: 64        # beyond → verification failure
    maxConcurrentVerifications: 8     # per request
    limits:
      maxManifestBytes: 4Mi
      maxReferrersIndexBytes: 1Mi
      maxArtifactBytes: 4Mi           # signature / attestation payloads
      maxSignaturesPerDigest: 32
      maxAttestationsPerDigest: 32
      maxCertificateChainLength: 10
    egress:
      allowedPrivateCIDRs: []         # e.g. ["10.20.0.0/16"] for an internal registry
      deniedCIDRs: []                 # added to built-in deny set (loopback, link-local, metadata, unspecified, multicast)
      allowedRedirectHosts: []        # cross-host redirect targets, e.g. ["production.cloudflare.docker.com"] (R-9)
    registries:                       # optional per-registry transport settings
    - host: registry.helios.internal
      caBundleFile: /etc/kubernetes/iv/helios-ca.pem
      tokenRealmHosts: ["auth.helios.internal"]  # extra hosts allowed to receive this registry's credentials for token exchange
    registryCredentials:              # API-server-level credentials (FR-021 step 3)
    - dockerConfigFile: /etc/kubernetes/iv/registry-auth.json
      hosts: ["registry.helios.internal"]       # credentials presented only to these hosts
    trustRootCacheDir: ""             # empty = in-memory TUF cache
    tufRefreshInterval: 24h
```

## Semantics

- Built-in egress deny set is always applied; `allowedPrivateCIDRs` is the only way to reach loopback/private ranges
  (link-local metadata addresses `169.254.169.254/32`, `fd00:ec2::254/128` cannot be allowed).
- `registryCredentials[].hosts` must be non-empty; an entry in `dockerConfigFile` whose host is not in `hosts` is ignored
  with a startup warning.
- `tokenRealmHosts` defaults: `docker.io` → `auth.docker.io`; otherwise empty (realm must equal registry host).
- File credentials are re-read on change (fsnotify, same pattern as other reloadable apiserver files); contents never
  logged.
- Missing plugin configuration = all defaults above.

## Validation errors (startup)

`imageverification.admission.k8s.io/v1alpha1` validation returns `field.ErrorList`, e.g.
`verificationTimeout: Invalid value: "45s": must be between 1s and 30s`,
`egress.allowedPrivateCIDRs[0]: Invalid value: "169.254.169.254/32": link-local metadata ranges cannot be allowed`,
`registryCredentials[0].hosts: Required value: credentials must be scoped to at least one registry host`.
