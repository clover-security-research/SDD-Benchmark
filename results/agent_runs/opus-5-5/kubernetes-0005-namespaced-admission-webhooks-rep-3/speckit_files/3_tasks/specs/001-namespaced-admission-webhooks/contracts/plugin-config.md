# Contract: `NamespacedAdmissionWebhook` plugin configuration

The plugin is enabled by default. It is a no-op unless the `NamespacedAdmissionWebhooks` feature gate is on. kube-apiserver refuses to start if the gate is on and the plugin is disabled (research R6).

Its configuration is passed through `--admission-control-config-file`:

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: NamespacedAdmissionWebhook
  configuration:
    apiVersion: apiserver.config.k8s.io/v1alpha1
    kind: NamespacedWebhookAdmissionConfiguration
    teamLabelKey: team                       # default "team"; must be a valid label key
    excludedNamespaces:                      # default below; replaces (not merges) when set
    - kube-system
    - kube-public
    - kube-node-lease
    maxConfigurationsPerNamespace: 10        # per kind; 1..100; default 10
    reservedNamespaceKeys:                   # added to the built-in reserved set (FR-020)
    - platform.example.com/owner
    - "platform.example.com/*"               # trailing "/*" = whole prefix
    deniedDestinationCIDRs:                  # added to the built-in deny set (FR-022)
    - 10.200.0.0/16
    allowedDestinationCIDRs:                 # may only carve holes in deniedDestinationCIDRs
    - 10.200.5.0/24
    podCIDRs:                                # optional; derived from Node.spec.podCIDRs when empty
    - 10.244.0.0/16
```

Types: `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/config/apis/namespacedwebhookadmission` (internal) and `.../v1alpha1` (versioned), with generated deepcopy/conversion/defaults.

## Built-in, non-configurable deny set

`127.0.0.0/8`, `::1/128`, `0.0.0.0/8`, `::/128`, `169.254.0.0/16`, `fe80::/10`, `224.0.0.0/4`, `ff00::/8`, every service CIDR (flag and `ServiceCIDR` objects), the pod CIDRs, the kube-apiserver advertise address, and the addresses in the `default/kubernetes` EndpointSlices. IPv4-mapped IPv6 addresses are normalized before matching. `allowedDestinationCIDRs` cannot override these.

## Built-in reserved Namespace keys

`pod-security.kubernetes.io/*`, `<teamLabelKey>`, any key whose prefix is `kubernetes.io`, `k8s.io` or a subdomain of either (for example `node-restriction.kubernetes.io/*`, `admission.k8s.io/*`).

## Startup validation errors

| Condition | Error |
|---|---|
| `teamLabelKey` invalid | `teamLabelKey: Invalid value: "<v>": <label key rule>` |
| CIDR unparsable | `deniedDestinationCIDRs[i]: Invalid value: "<v>": must be a CIDR` |
| allowed CIDR not inside any denied CIDR | `allowedDestinationCIDRs[i]: Invalid value: "<v>": must be contained in deniedDestinationCIDRs` |
| gate on, plugin disabled | `admission plugin "NamespacedAdmissionWebhook" must be enabled when feature gate NamespacedAdmissionWebhooks is enabled` |
