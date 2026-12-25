# Contract: API server configuration

## Enabling

```text
--feature-gates=ImageVerificationPolicy=true
--runtime-config=policy.k8s.io/v1alpha1=true
```

The gate without the API is a startup error. The API without the gate serves nothing and logs a warning. With the gate off, admission is unchanged.

## Flags

| Flag | Default | Valid values |
|---|---|---|
| `--image-verification-timeout` | `10s` | `1s` to `30s` |
| `--image-verification-cache-ttl` | `5m` | `0s` (no caching) to `1h` |
| `--image-verification-default-trust-root` | embedded public Sigstore root | Path to a Sigstore `trusted_root.json` |

Invalid values, an unreadable file, or setting a flag while the gate is off prevent startup. If a later file reload fails, the last good root stays active and an error is logged.

Names must be checked against PRD §11 (see [research R16](../research.md#r16-flags-plugin-configuration-and-names)).

## Plugin configuration

Optional, through `--admission-control-config-file`:

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: ImageVerificationPolicy
  configuration:
    apiVersion: imageverification.admission.k8s.io/v1alpha1
    kind: Configuration
    destinations:
      allowed: ["registry.helios.internal", "10.20.0.0/16"]   # if set, nothing else is reachable
      denied: ["10.96.0.0/12"]                                # takes precedence over allowed
    registryCredentialsFile: /etc/kubernetes/registry-auth.json
    registryCAs:
    - host: registry.helios.internal
      caFile: /etc/kubernetes/pki/registry-ca.crt
    cacheSize: 4096
    maxConcurrent: {perNamespace: 10, perRegistry: 25, total: 50}
```

Entries under `destinations` are host names, `*.` host suffixes or CIDRs. A host name allows that name, but its address is still checked. `perNamespace` must be lower than `perRegistry`, and `perRegistry` lower than `total`.

Loopback, link-local, multicast, unspecified and cloud metadata addresses are always blocked and cannot be allowed.

## Fixed limits

| Limit | Value |
|---|---|
| Manifest or index | 1 MiB |
| Attestation or bundle blob | 4 MiB |
| Total downloaded per image | 8 MiB |
| Signatures, and attestations, per image | 64 each |
| Redirects per call | 3 |
| Waiting verifications per namespace | 100 |

Exceeding a size or count limit is a failure. Exceeding the waiting limit is unavailability.
