# Contract: Operator Configuration

## Enabling

```text
--feature-gates=NamespacedAdmissionWebhooks=true
--runtime-config=admissionregistration.k8s.io/v1alpha1=true
```

The `NamespacedAdmissionWebhook` plugin is on by default. If the gate is on but the API or the plugin is disabled, the kinds are not served, nothing is called, and the API server logs which condition is missing.

Turning the gate off keeps stored configs in etcd and ignores them. They cannot be read or deleted until it is turned on again. To remove them, delete them first.

All API servers in a cluster must use the same settings.

## Plugin configuration

Read once at startup from `--admission-control-config-file`. Every field is optional; without a file, the defaults apply.

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: NamespacedAdmissionWebhook
  configuration:
    apiVersion: namespacedwebhook.admission.k8s.io/v1alpha1
    kind: NamespacedWebhookConfiguration
    teamLabelKey: team
    excludedNamespaces: [kube-system, kube-public, kube-node-lease]
    maxConfigurationsPerNamespace: 10
    additionalProtectedResources:
    - {group: networking.k8s.io, resource: networkpolicies}
    permittedNamespaceMetadataKeys: [cost-center, data-classification]
    deniedDestinations:
      cidrs: [10.0.0.0/8]
      hosts: ["*.corp.example"]
```

| Field | Default | Rules |
|---|---|---|
| `teamLabelKey` | `team` | Valid label key |
| `excludedNamespaces` | the three shown | Replaces the default list when set |
| `maxConfigurationsPerNamespace` | 10 | At least 1. Lowering it makes the newest excess configs ineffective |
| `additionalProtectedResources` | none | Adds to the built-in list, which cannot be reduced. Covers subresources |
| `permittedNamespaceMetadataKeys` | none | Labels and annotations. Startup fails if it contains the team label key, or a key under `kubernetes.io`, `k8s.io` or their subdomains |
| `deniedDestinations.cidrs` | none | Adds to the built-in refusals, for both `url` and `service` |
| `deniedDestinations.hosts` | none | Exact name, or `*.` followed by a suffix |

An invalid file stops the API server from starting, and the error names the field.

## Built-in protected resources

Including their subresources:

- everything in `admissionregistration.k8s.io`, `rbac.authorization.k8s.io`, `authentication.k8s.io` and `authorization.k8s.io`
- `serviceaccounts/token`
- `resourcequotas`, `limitranges`

## Points for operator documentation

- Set `uid` on a home namespace where users can create namespaces. Otherwise, someone who recreates a deleted home inherits its registration.
- Remove a team's registration when its home namespace is retired.
- Add the pod address range to `deniedDestinations.cidrs` to stop `url` reaching pods directly. This also blocks `service` where the API server routes to endpoints, and any Service whose endpoints are in that range, so leave it out if teams use in-cluster backends.
- Backends on the host network of a control-plane node are refused, because they share an address with the API server.
- `url` does not use `HTTP_PROXY` or `HTTPS_PROXY`.
- Platform mutators that must have the last word need `reinvocationPolicy: IfNeeded` or a matching validating rule.
- Third-party policies that exempt requesters by identity also exempt what a team webhook adds to those requesters' objects.
