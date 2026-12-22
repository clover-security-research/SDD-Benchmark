# Contract: `ImageVerification` admission plugin configuration

Implements FR-020, FR-021, FR-023–FR-025, FR-029–FR-030, FR-037. Supplied through the existing
`--admission-control-config-file`:

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: ImageVerification
  path: /etc/kubernetes/image-verification.yaml   # or inline `configuration:`
```

## Schema (`imageverification.admission.k8s.io/v1alpha1`, kind `ImageVerificationConfiguration`)

```yaml
apiVersion: imageverification.admission.k8s.io/v1alpha1
kind: ImageVerificationConfiguration
verificationTimeout: 10s          # FR-025; range 1s..30s; also capped by the request deadline
cache:
  ttl: 5m                         # FR-023; range 0 (disabled)..1h
  maxEntries: 10000               # FR-024; range 0..1_000_000
limits:                           # FR-029
  maxReferrers: 64                # per image, across pages
  maxAttestationBytes: 4Mi        # per attestation/signature payload
  maxTotalBytesPerImage: 16Mi     # all manifests + blobs fetched for one image
defaultTrustRoot:                 # FR-019
  type: PublicGood                # PublicGood | ClusterImageTrustBundle | None
  # clusterImageTrustBundleName: helios-private-sigstore   (when type=ClusterImageTrustBundle)
trustEndpointAllowlist:           # FR-020; exact scheme://host[:port] prefix match
- url: https://tuf.sigstore.helios.internal
  allowInternalAddresses: true    # required to reach RFC1918 / cluster-internal IPs
registryAllowInternal:            # registries (matched by normalized host) allowed to resolve to internal IPs
- host: registry.helios.internal
insecureHTTPHosts: []             # test only; logged at startup with a warning
namespaceExemptions:              # FR-030
  enabled: false                  # default
  nonExemptibleNamespaces: [prod-payments]
instanceCredentials:              # FR-021; never used for any other host
- host: registry.helios.internal
  dockerConfigPath: /etc/kubernetes/image-verification/registry-creds.json
```

## Semantics

- Missing file or missing fields fall back to the defaults shown. Validation errors stop apiserver
  startup with `ImageVerificationConfiguration: <field path>: <reason>`.
- `defaultTrustRoot.type: PublicGood` implicitly allowlists `https://tuf-repo-cdn.sigstore.dev` only.
  `None` makes keyless policies without `trustRootRef` report `TrustResolved=False`.
- Registry hosts never need allowlisting. They are reachable only when some policy's `matchImages` host
  matches them exactly. Internal-address resolution is refused unless the host is listed in
  `registryAllowInternal`.
- The config is read once at startup. Changes require an apiserver restart (Alpha).
- The file may reference credential files. Their contents are never logged or echoed.
