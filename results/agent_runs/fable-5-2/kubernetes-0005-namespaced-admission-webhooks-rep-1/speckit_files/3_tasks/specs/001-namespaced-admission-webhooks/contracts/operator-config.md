# Contract: operator configuration

## Enabling

```text
kube-apiserver \
  --feature-gates=NamespacedAdmissionWebhooks=true \
  --runtime-config=admissionregistration.k8s.io/v1alpha1=true \
  --namespaced-admission-webhook-config=/etc/kubernetes/namespaced-webhooks.yaml   # optional
```

- Gate off: resources not served, plugins inert, stored objects kept and ignored.
- Gate on, resources not enabled in runtime-config: plugins inert.
- Flag set while the gate is off: start-up error naming the gate.
- The plugins `NamespacedMutatingAdmissionWebhook` and `NamespacedValidatingAdmissionWebhook` are in the default-enabled set and can be turned off with `--disable-admission-plugins`.

## File

Strictly decoded; unknown fields are a start-up error. The file is re-read when it changes; an invalid new version is logged and the last valid one stays in force.

```yaml
apiVersion: apiserver.config.k8s.io/v1alpha1
kind: NamespacedAdmissionWebhookConfiguration

# Label key that defines a team. Default: team
teamLabelKey: team

# Never covered, never usable as a cross-namespace Secret source.
# Default: [kube-system, kube-public, kube-node-lease]. Setting it replaces the default.
excludedNamespaces: [kube-system, kube-public, kube-node-lease, platform-system]

# Both kinds counted together. Default: 10
maxConfigurationsPerNamespace: 10

# Total time namespaced webhooks may take for one request. Default: 30
requestBudgetSeconds: 30

# The only namespaces in which scope: Team is honoured.
# uid is required; get it with: kubectl get ns payments-home -o jsonpath='{.metadata.uid}'
teamHomes:
- team: payments
  namespace: payments-home
  uid: 6f1c7c0e-0d0b-4c3e-9a55-3f2a1b7d9e10

# Added to the built-in list (roles, rolebindings, resourcequotas, limitranges and the
# two namespaced webhook configuration resources). Built-ins cannot be removed.
additionalProtectedResources:
- group: networking.k8s.io
  resource: networkpolicies

# Namespace label/annotation keys namespaced webhooks may not add, change or remove,
# in addition to *.kubernetes.io, *.k8s.io and teamLabelKey. A trailing "/" reserves a prefix.
reservedNamespaceKeys:
- platform.example.com/
- cost-owner

# Extra address ranges treated as cluster-internal for url webhooks (for example public pod CIDRs).
internalCIDRs:
- 203.0.113.0/24

# Exceptions to the internal-address refusal for url webhooks.
allowedInternalDestinations:
- cidr: 10.20.30.0/28
  ports: [443]
```

## Validation

| Field | Rule |
|---|---|
| `teamLabelKey` | Valid label key; not in a `kubernetes.io` / `k8s.io` domain |
| `excludedNamespaces[]` | DNS labels |
| `maxConfigurationsPerNamespace` | 0–100 (0 blocks all new configs) |
| `requestBudgetSeconds` | 1–60 |
| `teamHomes[]` | `team` a valid label value and non-empty; `namespace` a DNS label, not excluded; `uid` non-empty; `(team, namespace)` unique |
| `additionalProtectedResources[]` | `resource` non-empty, lower case, no `/` |
| `reservedNamespaceKeys[]` | Valid label key or key prefix ending in `/` |
| `internalCIDRs[]`, `allowedInternalDestinations[].cidr` | Valid CIDR |
| `allowedInternalDestinations[].ports[]` | 1–65535; empty means any |

## Destinations refused by default for `url` webhooks

Loopback, link-local, unspecified, multicast, RFC 1918, RFC 6598, IPv6 unique-local, the IPv4-mapped and NAT64 forms of those, the API server's service CIDRs, node addresses, the API server's own addresses, and `internalCIDRs`. The check is applied to the address the connection is made to, on every connection and every redirect hop.

## Effect of changing settings on existing objects

| Change | Effect |
|---|---|
| Lower `maxConfigurationsPerNamespace` | Existing configs keep working; creates are refused until below the limit |
| Remove a `teamHomes` entry | `Team` webhooks there cover only their own namespace; `CoverageHonored=False` |
| Add a namespace to `excludedNamespaces` | No namespaced webhook is called there; configs stored in it become inert |
| Add a protected resource | Namespaced webhooks stop being called for it |
