# Contract: Operator Configuration

## Feature gate

`ImageVerificationPolicy` (Alpha, default `false`). It requires the `admissionregistration.k8s.io/v1alpha1` runtime-config. Enable the plugin with `--enable-admission-plugins=ImageVerification`. The plugin is not in the default-enabled set.

## kube-apiserver flags

| Flag | Default | Purpose |
|------|---------|---------|
| `--image-verification-timeout` | `10s` | Total budget per admission request (FR-019, FR-030) |
| `--image-verification-cache-ttl` | `5m` | Decision lifetime (FR-020) |
| `--image-verification-cache-size` | `10000` | Max cached decisions |
| `--image-verification-max-concurrency` | `16` | Global in-flight verifications |
| `--image-verification-trust-root-file` | built-in Sigstore snapshot | Default trust root (FR-012) |
| `--image-verification-config` | unset | File for the access config below |

## Access config file (`--image-verification-config`)

```yaml
apiVersion: apiserver.config.k8s.io/v1alpha1
kind: ImageVerificationConfiguration
allowedDestinations: ["10.20.0.0/16"]   # exceptions to the FR-017 deny ranges
plainHTTPHosts: ["registry.internal:5000"]
credentialHosts:                         # API-server credentials only for these
- host: registry.example
  secretFile: /etc/kubernetes/registry-creds.json
```

Loopback, link-local, metadata and cluster-internal ranges are refused unless covered by `allowedDestinations`. Configuration errors fail API server startup with the offending key named.
