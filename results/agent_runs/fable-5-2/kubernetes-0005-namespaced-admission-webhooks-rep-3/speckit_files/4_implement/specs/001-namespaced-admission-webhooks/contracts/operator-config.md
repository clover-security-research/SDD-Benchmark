# Contract: Operator configuration

## Switches

| Switch | Value | Effect |
|---|---|---|
| `--feature-gates=NamespacedAdmissionWebhooks=true` | alpha, default `false` | Enables dispatch. Off: no team webhook is called; stored configs are ignored. |
| `--runtime-config=admissionregistration.k8s.io/v1alpha1=true` | | Serves the two kinds. Start-up fails if the gate is on and the kinds are not served. |
| `--namespaced-admission-webhook-config=<path>` | optional | File below. Omitted: all defaults. Setting it with the gate off is an error. |
| `--disable-admission-plugins=NamespacedMutatingAdmissionWebhook,NamespacedValidatingAdmissionWebhook` | | Stops dispatch for that phase. Write-time checks still apply. |

## File

```yaml
apiVersion: apiserver.config.k8s.io/v1alpha1
kind: NamespacedAdmissionWebhookConfiguration
teamLabelKey: team                       # default "team"
enableTeamScope: false                   # default false
excludedNamespaces:                      # default: the three below; setting the field replaces the list
- kube-system
- kube-public
- kube-node-lease
maxConfigurationsPerNamespace: 10        # default 10, range 1..100
additionalProtectedNamespaceKeys:        # default empty; exact keys or "prefix/*"
- billing.example.com/*
deniedDestinationCIDRs:                  # default empty; added to the built-in denials
- 10.0.0.0/8
```

Decoded strictly: unknown fields and duplicate keys fail start-up.

## Field rules

| Field | Validation | Notes |
|---|---|---|
| `teamLabelKey` | Valid label key. | Always a protected Namespace key. |
| `enableTeamScope` | bool | Setting `true` is the operator's declaration that team label values are assigned only through a process that verifies team ownership. While `false`, writes with `scope: Team` are rejected and stored ones act as `Namespace`. |
| `excludedNamespaces` | Valid namespace names. | Never covered; configs in them have no effect; Secrets in them cannot be referenced from other namespaces. |
| `maxConfigurationsPerNamespace` | 1–100 | Counted across both kinds. Lowering it does not remove existing configs. |
| `additionalProtectedNamespaceKeys` | Label/annotation keys, or `<dns-prefix>/*`. | Added to `pod-security.kubernetes.io/*`, the team label, and everything under `kubernetes.io` / `k8s.io`. Applies to labels and annotations alike. |
| `deniedDestinationCIDRs` | Valid IPv4/IPv6 CIDRs. | Loopback, link-local (unicast and multicast) and unspecified addresses are denied regardless. Operators whose control plane can reach sensitive private ranges should list them. |

## Behaviour operators should know

- The file is read once at start-up. All API servers in a cluster must use the same file.
- Team webhooks are called without any API server credential and without the environment HTTP proxy. With an egress selector, the `cluster` network is used for `service` destinations and `controlplane` for `url` destinations, dialling an address the API server has already resolved and checked.
- Team mutations run after cluster-level mutating webhooks and policies. Anything that must hold has to be enforced in validation (validating webhooks, validating admission policies, Pod Security Admission), which always sees the final object.
- Cluster-level webhooks and policies are called for writes to the two new kinds, so the platform can constrain team configs with its existing tools.
- Resources served by aggregated API servers are not covered.
