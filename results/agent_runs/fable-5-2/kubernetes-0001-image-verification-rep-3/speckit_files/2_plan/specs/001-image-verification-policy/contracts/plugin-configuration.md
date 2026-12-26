# Contract: Enablement and Plugin Configuration

## Feature gate

| Name | Stage | Default | Since | Component |
|---|---|---|---|---|
| `ImageVerificationPolicy` | Alpha | `false` | v1.38 | kube-apiserver |

## Enabling

```text
kube-apiserver \
  --feature-gates=ImageVerificationPolicy=true \
  --runtime-config=admissionregistration.k8s.io/v1alpha1=true \
  --admission-control-config-file=/etc/kubernetes/admission.yaml     # optional
```

- The admission plugin `ImageVerificationPolicy` is in the default-enabled plugin set and does nothing while the gate is off. It can also be removed with `--disable-admission-plugins=ImageVerificationPolicy`.
- Gate on but `admissionregistration.k8s.io/v1alpha1` not served: kube-apiserver refuses to start with
  `the ImageVerificationPolicy feature gate requires admissionregistration.k8s.io/v1alpha1; add --runtime-config=admissionregistration.k8s.io/v1alpha1=true or disable the feature gate`.
- Gate off: the five resources are absent from discovery and return 404; no verification, outbound connection, exemption handling or Namespace annotation check takes place (FR-050). Objects already stored stay in etcd and reappear when the gate is turned on again.

## Plugin configuration kind

Supplied through the standard `AdmissionConfiguration` file. Every field is optional.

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
    cacheSize: 10000
    exemptNamespaces: [kube-system, kube-public, kube-node-lease]
    defaultTrustRoot:
      transparencyLogURL: https://rekor.sigstore.dev
      certificateAuthorityURL: https://fulcio.sigstore.dev
      # metadataMirror, rootCertificates, transparencyLogPublicKeys: same shape as ImageTrustBundle.spec.trustRoot
    allowedNamespacedTrustEndpoints: []
    registryCredentialsFile: ""
    caFile: ""
```

| Field | Type | Default | Validation | Meaning |
|---|---|---|---|---|
| `verificationTimeout` | duration | `10s` | 1s..30s | Deadline for all verification work of one admission request (FR-040, FR-051). |
| `cacheTTL` | duration | `5m` | 0..1h; `0` disables the cache | Lifetime of a cached decision (FR-036). |
| `cacheSize` | int | `10000` | 0..1,000,000 | Maximum cached decisions per API server. |
| `exemptNamespaces` | list of string | the three control-plane namespaces | valid namespace names | Namespaces outside every policy. Setting the list replaces the default; listing fewer opts control-plane namespaces in (FR-014). |
| `defaultTrustRoot` | trust root | public Sigstore endpoints | same rules as `ImageTrustBundle.spec.trustRoot` | Used for keyless policies with no other trust root (FR-021). |
| `allowedNamespacedTrustEndpoints` | list of URL origins | empty | `https://host[:port]`, no path | Origins a namespaced `ImageTrustBundle` may name in `trustRoot` (FR-029). |
| `registryCredentialsFile` | path | empty | readable docker `config.json` | Registry credentials for the API server, tried last (FR-034). |
| `caFile` | path | empty | PEM bundle | Extra CAs trusted for registries and trust endpoints, in addition to system roots. |

Unknown fields and invalid values fail kube-apiserver startup with the offending field path (strict decoding).

All API server replicas must use the same configuration for decisions to be replica-independent.

## Fixed limits (not configurable at Alpha)

| Limit | Value | On exceed |
|---|---|---|
| Manifest or index size | 1 MiB | `LimitExceeded` |
| Signature payload size | 64 KiB | `LimitExceeded` |
| Attestation envelope size | 4 MiB | `LimitExceeded` |
| Signature candidates per image | 50 | `LimitExceeded` |
| Attestation candidates per image | 50 | `LimitExceeded` |
| Bytes fetched per admission request | 64 MiB | `LimitExceeded` |
| Redirects per request | 5 | `LimitExceeded` |
| Concurrent image verifications per admission request | 8 | queued within the deadline |
| Audit annotation size | 8 KiB | truncated, `truncated: true` |

## Outbound behaviour

- Destinations: registries of in-scope images (and the token realm they advertise); trust endpoints of the resolved trust root.
- HTTPS only. Environment proxy variables are not honoured.
- Connections to loopback, link-local (incl. `169.254.0.0/16`, `fe80::/10`), unspecified and multicast addresses are refused at dial time, after name resolution, on every hop.
- Credentials are sent only to the registry they are configured for and never across a redirect to another host.
