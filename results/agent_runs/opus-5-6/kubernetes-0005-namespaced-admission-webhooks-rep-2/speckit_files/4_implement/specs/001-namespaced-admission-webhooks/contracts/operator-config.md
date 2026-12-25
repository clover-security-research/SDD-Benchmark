# Contract: Operator settings

kube-apiserver flag: `--namespaced-admission-webhook-config=<file>`. Refused if the gate is off. Read at startup; use the same file on every API server.

```yaml
apiVersion: apiserver.config.k8s.io/v1alpha1
kind: NamespacedAdmissionWebhookConfiguration
teamLabelKey: team
excludedNamespaces: [kube-system, kube-public, kube-node-lease]
maxConfigurationsPerNamespace: 10
allowedPrivateCIDRs: []             # for URL destinations
deniedCIDRs: []                     # extra; wins over allowed
deniedHosts: []                     # e.g. external API server names
mutationProtectedResources: []      # added to the built-in list: {group, resource}
mutationExemptUsers: []             # exact names
mutationExemptGroups: []
namespaceMutableLabelKeys: []
```

Values shown are the defaults.

| Field | Validation |
|---|---|
| `teamLabelKey` | qualified name |
| `excludedNamespaces` | valid names; a given list replaces the default |
| `maxConfigurationsPerNamespace` | at least 1 |
| CIDRs | parseable; `allowedPrivateCIDRs` must lie within private ranges and cannot unlock always-forbidden addresses |
| `mutationProtectedResources` | resource without subresource; built-ins (ResourceQuota, LimitRange, Role, RoleBinding) cannot be removed |
| `namespaceMutableLabelKeys` | qualified names; not `teamLabelKey`; prefix not `kubernetes.io`, `k8s.io` or a subdomain |

An invalid file stops startup and the error names the field. The gate also requires `--runtime-config=admissionregistration.k8s.io/v1alpha1=true`.
