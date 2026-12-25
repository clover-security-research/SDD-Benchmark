# Contract: ImageVerificationConfiguration

Passed via `--admission-control-config-file` under plugin name `ImageVerification`.

```yaml
apiVersion: apiserver.config.k8s.io/v1alpha1
kind: AdmissionConfiguration
plugins:
- name: ImageVerification
  configuration:
    apiVersion: imageverification.admission.k8s.io/v1alpha1
    kind: ImageVerificationConfiguration
    verificationTimeout: 10s
    cacheTTL: 5m
    cacheMaxEntries: 10000
    maxAttestationBytes: 1048576
    maxReferrers: 50
    defaultTrustRoot: {}            # empty = public-good Sigstore
    allowedRegistryEndpoints: []    # explicit opt-in for loopback/private hosts, host:port
    instanceCredentials: []         # [{host, secretFile}] used only for listed hosts
```

Validation: durations positive; hosts are exact names (no wildcards) for `instanceCredentials`; secret files readable at startup. Absent config uses the defaults shown.
