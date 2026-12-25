# Contract: Operator settings

File passed with `--namespaced-admission-webhook-config`. Optional; defaults apply without it. Read once at startup and must be the same on every API server. Unknown fields and invalid values fail startup.

```yaml
apiVersion: apiserver.config.k8s.io/v1alpha1
kind: NamespacedAdmissionWebhookConfiguration
teamLabelKey: team
excludedNamespaces: [kube-system, kube-public, kube-node-lease]
maxConfigurations: 10
maxConcurrentCallsPerTeam: 20
additionalProtectedResources:
- {group: cert-manager.io, resource: certificates}
mutationExemptRequesters:
  users: ["system:serviceaccount:platform:label-sync"]
  groups: ["system:masters"]
approvedNamespaceLabelKeys: [cost-center, data-classification]
allowedPrivateCIDRs: [10.20.0.0/16]
additionalAPIServerCIDRs: [203.0.113.10/32]
```

| Field | Default | Rules |
|---|---|---|
| `teamLabelKey` | `team` | Valid label key |
| `excludedNamespaces` | the three shown | Replaces the default list when set |
| `maxConfigurations` | 10 | At least 1. Applies per namespace and, for Team scope, per team value |
| `maxConcurrentCallsPerTeam` | 20 | At least 1. Per API server |
| `additionalProtectedResources` | empty | Added to the built-in list, which cannot be reduced |
| `mutationExemptRequesters` | empty | Exact user and group names |
| `approvedNamespaceLabelKeys` | empty | Must not contain `teamLabelKey` or any key in `kubernetes.io`, `k8s.io` or their subdomains |
| `allowedPrivateCIDRs` | empty | Valid CIDRs. Cannot unblock the always-blocked addresses |
| `additionalAPIServerCIDRs` | empty | Always blocked. Use for load balancer addresses in front of the API server |

## What operators must be told

- Fill in `mutationExemptRequesters` before enabling the gate. List every identity that Pod Security or cluster policy exempts or trusts, because a team patch is otherwise judged under that identity.
- Do not approve Namespace label keys that policy selectors use.
- List every API server load balancer address in `additionalAPIServerCIDRs`.
- API servers must reach Pod IPs directly or through the `cluster` egress selector. HTTP proxies are not used.
- Restrict who can submit configs through a cluster-admin GitOps account, since write-time checks evaluate that account.
- Aggregated API servers are not covered.
- Team mutation can override platform mutation. Enforce anything mandatory with validation too.
