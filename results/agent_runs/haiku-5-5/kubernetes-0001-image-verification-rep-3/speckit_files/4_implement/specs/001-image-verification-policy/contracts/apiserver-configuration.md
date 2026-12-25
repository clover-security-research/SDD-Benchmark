# Contract: kube-apiserver configuration for image verification

**Feature**: [../spec.md](../spec.md) | **Research**: D3, D6, D10, D11

## Feature gate (FR-034)

- Name: `ImageVerificationPolicy`
- Stage: Alpha, version 1.38, the binary version of this checkout (research D11; the PRD label 1.39 is confirmed before merge)
- Default: `false`
- Enabling the gate installs the `admissionregistration.k8s.io/v1alpha1` image verification kinds (when that version is also enabled) and activates the `ImageVerificationPolicy` admission plugin.

## Admission plugin

- Name: `ImageVerificationPolicy`
- Position: after `MutatingAdmissionWebhook` and `ImagePolicyWebhook`, before `ValidatingAdmissionPolicy` (research D3).
- Handles: Pod `CREATE`, Pod `UPDATE` (including `pods/ephemeralcontainers`).
- Not enabled by default in the admission plugin list. Enabled when the gate is on.

## Plugin configuration (FR-035)

Provided through `--admission-control-config-file` as an `AdmissionConfiguration` entry:

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: ImageVerificationPolicy
  configuration:
    apiVersion: imageverification.admission.k8s.io/v1alpha1
    kind: ImageVerificationConfiguration
    defaultTimeout: 10s          # FR-018; applies when a policy has no spec.timeout
    defaultCacheTTL: 5m          # FR-021; applies when a policy has no spec.cacheTTL
    defaultTrustRoot:            # FR-012; defaults to public Sigstore when omitted
      transparencyLogURL: https://rekor.sigstore.dev
      certificateAuthorityURL: https://fulcio.sigstore.dev
    clusterCredentialsFile: /etc/kubernetes/image-verification/config.json   # FR-015, Docker config format
```

Rules:

- `defaultTimeout` must be greater than 0 and no more than 60 s. Values outside that range fail apiserver startup with the value and the allowed range in the error.
- `defaultCacheTTL` must be greater than 0. Zero disables caching and is reported at startup as a warning.
- `clusterCredentialsFile` is optional. When set, it is read at startup; an unreadable file fails startup with the path in the error. Changes require an apiserver restart in Alpha.
- A missing configuration section uses the defaults above with the public Sigstore trust root.

## Command-line flags

None are added in Alpha. All settings are in the admission configuration file (research D10).

## Operational notes

- The plugin needs outbound HTTPS to registries and to trust endpoints. Air-gapped clusters set `defaultTrustRoot` to a private Sigstore deployment and use internal registries (spec Dependencies).
- Control-plane namespaces, including `kube-system`, are excluded unless a policy or binding opts them in (FR-027).
