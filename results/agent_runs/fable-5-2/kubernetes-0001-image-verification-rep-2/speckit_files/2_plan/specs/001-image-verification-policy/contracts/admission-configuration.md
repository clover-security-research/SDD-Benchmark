# Contract: instance configuration

Supplied through the existing `--admission-control-config-file` under plugin name `ImageVerificationPolicy`. All fields optional; an absent configuration yields the defaults. Unknown fields are a startup error (strict decoding).

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
  - name: ImageVerificationPolicy
    configuration:
      apiVersion: imageverification.admission.k8s.io/v1alpha1
      kind: Configuration
      verificationTimeout: 10s
      cacheTTL: 5m
      defaultTrustRootFile: /etc/kubernetes/sigstore/trusted_root.json
      registryCABundleFile: /etc/kubernetes/pki/registry-ca.crt
      registryCredentials:
        - registries: ["registry.example", "mirror.example:5000"]
          dockerConfigJSONFile: /etc/kubernetes/registry/config.json
      tokenServices:
        - registry: registry.example
          host: auth.example
      allowedHostLocalDestinations: []
      additionalDeniedCIDRs: ["10.96.0.0/12"]
```

| Field | Default | Validation / meaning |
|---|---|---|
| `verificationTimeout` | `10s` | 1s–25s. Upper bound on time added to one admission request. |
| `cacheTTL` | `5m` | 0–1h. `0` disables caching. |
| `defaultTrustRootFile` | unset | Sigstore `trusted_root.json`. Used by keyless policies with no `trustRootRef`. Unset ⇒ such policies fail with `TrustUnavailable`. Reloaded on change; a file that fails to parse keeps the last good content and logs an error. |
| `registryCABundleFile` | unset | PEM bundle appended to the system roots for registry and token-service TLS. |
| `registryCredentials[].registries` | — | Required, non-empty. Exact canonical `host[:port]`; no wildcards. A host may appear in one entry only. |
| `registryCredentials[].dockerConfigJSONFile` | — | Required. Only `auths` entries whose host is in `registries` are used; others are ignored with a startup warning. Reloaded on change. |
| `tokenServices[]` | `docker.io → auth.docker.io` | Hosts, other than the registry itself, to which that registry's credentials may be sent for token exchange. |
| `allowedHostLocalDestinations` | empty | Exact `host:port` entries exempt from the address guard (loopback, link-local, unspecified, multicast). |
| `additionalDeniedCIDRs` | empty | Extra ranges the plugin must never connect to. |

There is no option to disable TLS, skip certificate verification, or honour proxy environment variables.

Invalid configuration prevents `kube-apiserver` from starting, with the field path and reason.
