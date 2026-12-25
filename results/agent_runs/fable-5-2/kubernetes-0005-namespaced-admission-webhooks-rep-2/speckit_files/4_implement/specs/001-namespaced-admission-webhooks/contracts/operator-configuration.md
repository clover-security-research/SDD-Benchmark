# Contract: operator configuration

## Switches

| Switch | Value | Effect |
|---|---|---|
| `--feature-gates=NamespacedAdmissionWebhooks=true` | alpha, default `false` | Enables dispatch, default-role rules, the status controller. |
| `--runtime-config=admissionregistration.k8s.io/v1alpha1=true` | standard alpha API switch | Serves the four resources. |
| `--namespaced-admission-webhook-config=<path>` | optional | Operator settings below. Setting it with the gate off is a startup error. An invalid file is a startup error naming the field. |
| `--disable-admission-plugins=NamespacedAdmissionWebhook` | optional | Removes the plugin from the chain; no dispatch and no team-label authorization. |

Gate on, API not served: the plugin is inert and logs one warning at startup. Gate off, API served: objects can be written and are validated and authorized as usual, but nothing is called.

All API servers in a control plane must agree on these for enforcement to be reliable (alpha limitation).

## Settings file

```yaml
apiVersion: apiserver.config.k8s.io/v1alpha1
kind: NamespacedAdmissionWebhookConfiguration

# Namespace label that defines a team. Unset: `scope: Team` is rejected and ignored.
teamLabel: platform.example.com/team

# Never covered; configs cannot be created here. The three kube-* namespaces are always included.
excludedNamespaces: [kube-system, kube-public, kube-node-lease, platform-system]

maxConfigurationsPerNamespace: 10        # per kind
maxTeamConfigurationsPerTeam: 10         # per kind, configs containing a Team-scoped webhook
maxInFlightCallsPerNamespace: 50

destinations:
  # Added to the built-in reserved ranges. Put pod and node networks here if they are public ranges.
  reservedCIDRs: [203.0.113.0/24]
  # Exceptions to reserved ranges.
  allowedCIDRs: [10.20.30.0/28]
  allowedHosts: [policy.internal.example]
  # Extra API server addresses (external LB name or IP), always refused.
  apiServerAddresses: [api.cluster.example]

namespaceObjects:
  allowedLabelKeys: [cost-center, data-classification]
  allowedAnnotationKeys: []

mutationExempt:
  groups: [system:masters]
  users: ["system:serviceaccount:platform-system:namespace-provisioner"]

auditPatches: true
```

## Destination rules

| Class | Members | Operator can allow? |
|---|---|---|
| Never allowed | loopback, link-local (incl. `169.254.169.254`), unspecified, multicast, broadcast; `kubernetes` Service ClusterIP and endpoints; API server advertise/bind addresses; `apiServerAddresses` | No |
| Reserved | `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `100.64.0.0/10`, `fc00::/7`, `64:ff9b::/96`, configured Service CIDRs, `reservedCIDRs` | Yes: `allowedCIDRs`, `allowedHosts` |
| Everything else | public addresses | Allowed |

- Applied to URL destinations on the address actually dialled, per connection and per redirect hop.
- Service destinations skip the Reserved class (pods live there) but not Never allowed, and must be a selector-backed, non-ExternalName Service in the team's own namespaces.
- `allowedHosts` matches the URL hostname exactly and permits reserved addresses for that name only.
- `HTTP_PROXY` / `HTTPS_PROXY` are not used for these calls. An egress selector, if configured, is.

## Granting team assignment

With `teamLabel` set, only identities allowed `assign` on `namespaceteams` for a given value may set, change or remove that value on a Namespace. Example for provisioning automation limited to two teams:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata: {name: assign-payments-claims}
rules:
- apiGroups: [admissionregistration.k8s.io]
  resources: [namespaceteams]
  verbs: [assign]
  resourceNames: [payments, claims]
```

Operator responsibilities that the API server cannot check:

- Labels present before `teamLabel` was configured were never authorized; audit them first.
- Automation granted `assign` must verify that whoever asked for a namespace belongs to the team.
- Identities that cluster policies exempt by name should be listed under `mutationExempt`.
- Pod and node networks outside the built-in reserved ranges belong in `reservedCIDRs`.

## Disabling

Turn the gate off (or disable the plugin): calls stop at once, objects stay in storage untouched, default-role rules are removed at the next RBAC reconcile. No migration either way.
