# Contract: Operator Configuration

Supplied in `--admission-control-config-file` under each of the `MutatingAdmissionWebhook` and `ValidatingAdmissionWebhook` plugins (shared defaults; applied at start-up).

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: ValidatingAdmissionWebhook
  configuration:
    apiVersion: apiserver.config.k8s.io/v1alpha1
    kind: NamespacedWebhookConfiguration
    teamLabelKey: team
    excludedNamespaces: [kube-system, kube-public, kube-node-lease]
    maxConfigsPerNamespace: 10
    aggregateTimeout: 30s
    maxCallsPerRequest: 50
    destinationPolicy:
      denyCIDRs: []          # appended to built-ins: loopback, link-local, metadata, control-plane
      allowedURLPrefixes: [] # empty = any https URL not denied
    protectedKeys: []        # appended to built-ins
```

| Field | Default | Validation |
|-------|---------|------------|
| `teamLabelKey` | `team` | non-empty qualified name |
| `excludedNamespaces` | the three system namespaces | valid DNS labels |
| `maxConfigsPerNamespace` | 10 | 1–100 |
| `aggregateTimeout` | 30s | 1s–5m |
| `maxCallsPerRequest` | 50 | 1–500 |
| `destinationPolicy` | built-ins only | CIDRs parse; prefixes are `https://` |
| `protectedKeys` | built-ins | additive only |

With the gate off the block is ignored. An unknown field or invalid value fails apiserver start-up with a message naming the field.
