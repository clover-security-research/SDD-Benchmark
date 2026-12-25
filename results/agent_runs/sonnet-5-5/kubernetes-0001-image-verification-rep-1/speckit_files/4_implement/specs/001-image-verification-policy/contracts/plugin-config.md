# Contract: admission plugin configuration

Passed through `--admission-control-config-file` as a plugin entry named `ImageVerification`.

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: ImageVerification
  configuration:
    apiVersion: imageverification.admission.k8s.io/v1alpha1
    kind: ImageVerificationConfiguration
    timeout: 10s              # whole admission request, FR-026
    cacheTTL: 5m              # FR-022
    cacheMaxEntries: 10000
    defaultTrustRoot: {sigstorePublicGood: true}   # or {trustBundleName: <cluster bundle>}
    outboundAllowlist:
      hosts: ["registry.example", "*.pkg.dev"]
      allowPrivateAddresses: false                 # loopback/link-local/cluster/metadata refused unless true
    operatorPullCredentials: {}                      # empty = none (FR-020)
```

Validation: `timeout` 1s..60s; `cacheTTL` 0..1h; allowlist host patterns anchored, no bare `*`.
Unknown fields are errors. The plugin is inert unless the `ImageVerificationPolicy` feature gate is on.
