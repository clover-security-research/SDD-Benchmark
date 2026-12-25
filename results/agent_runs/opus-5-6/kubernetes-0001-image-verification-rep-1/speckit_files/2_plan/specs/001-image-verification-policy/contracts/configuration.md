# Contract: Operator configuration

## Enabling

```text
--feature-gates=ImageVerificationPolicy=true
--runtime-config=policy.k8s.io/v1alpha1=true
--admission-control-config-file=/etc/kubernetes/admission.yaml   # optional
```

With the gate on and the API not enabled, kube-apiserver exits at startup with an error naming the `--runtime-config` value to add.

## Plugin configuration

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: ImageVerificationPolicy
  configuration:
    apiVersion: imageverification.admission.k8s.io/v1alpha1
    kind: ImageVerificationConfiguration
    verificationTimeout: 10s
    cacheTTL: 5m
    defaultTrustRoot:
      file: /etc/kubernetes/sigstore/trusted_root.json
    registryCredentialsFile: /etc/kubernetes/registry-auth.json
    registryCAFile: /etc/kubernetes/registry-ca.pem
```

| Field | Default | Rules |
|---|---|---|
| `verificationTimeout` | `10s` | 1s to 25s. Per image, across all policies |
| `cacheTTL` | `5m` | 0s to 1h. `0s` disables result caching |
| `defaultTrustRoot` | public Sigstore | At most one of `file` (a `trusted_root.json`) or `tuf` (`url` and `rootFile`) |
| `registryCredentialsFile` | none | Docker `config.json` format |
| `registryCAFile` | none | PEM, added to the system roots |

Unknown fields, invalid values and unreadable files prevent startup. Files are read once; changes need a restart. Concurrency and content limits are fixed in Alpha (research R12).

If `defaultTrustRoot` is set, public Sigstore is never contacted.

## Limitations in Alpha

- `HTTPS_PROXY` and the egress selector are not used. The API server must reach registries directly.
- Registries must use HTTPS. Loopback registries are always refused.
- Private-network registries, and any private token or blob host they redirect to, must be named literally in a policy's image patterns or a `ClusterImageTrustBundle`.
