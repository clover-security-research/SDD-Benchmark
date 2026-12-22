# Contract: operator configuration, feature gate, RBAC

## Feature gate and enablement

```
kube-apiserver \
  --feature-gates=NamespacedAdmissionWebhooks=true \
  --runtime-config=admissionregistration.k8s.io/v1alpha1=true \
  [--namespaced-admission-webhook-config=/etc/kubernetes/namespaced-webhooks.yaml]
```

- **Gate off**: the resources aren't served, the plugins are no-ops, and stored objects stay in etcd untouched (FR-033).
- **Gate on**: `NamespacedMutatingAdmissionWebhook` and `NamespacedValidatingAdmissionWebhook` are enabled by default. They can be disabled with `--disable-admission-plugins`.
- **Config flag**: `--namespaced-admission-webhook-config` without the gate is a startup error: `--namespaced-admission-webhook-config requires the NamespacedAdmissionWebhooks feature gate`.

## Operator config file

```yaml
apiVersion: apiserver.config.k8s.io/v1alpha1
kind: NamespacedWebhookAdmissionConfiguration
teamLabelKey: team                       # default "team"
excludedNamespaces: [platform-system]    # kube-system, kube-public, kube-node-lease are always added
maxConfigurationsPerNamespace: 10        # 1..100
maxWebhooksPerRequest: 50                # 1..500
sharedCredentialNamespaces: [platform-policy]
deniedDestinationCIDRs: [10.0.0.0/24, 172.16.0.0/12]   # in addition to loopback/link-local/unspecified
protectedNamespaceKeyPrefixes: [cost.platform.example/]
```

The file is read at startup only. Validation errors fail startup with `<field>: <reason>`. Field rules are in [data-model.md §9](../data-model.md).

## RBAC additions (bootstrap policy, only while the gate is on)

```yaml
# aggregate-to-admin
- apiGroups: [admissionregistration.k8s.io]
  resources: [namespacedvalidatingwebhookconfigurations, namespacedmutatingwebhookconfigurations]
  verbs: [create, update, patch, delete, deletecollection]
# aggregate-to-view (therefore edit and admin)
- apiGroups: [admissionregistration.k8s.io]
  resources:
  - namespacedvalidatingwebhookconfigurations
  - namespacedvalidatingwebhookconfigurations/status
  - namespacedmutatingwebhookconfigurations
  - namespacedmutatingwebhookconfigurations/status
  verbs: [get, list, watch]
- apiGroups: [admissionregistration.k8s.io]
  resources: [namespacedwebhookcoveragereviews]
  verbs: [create]
```

### Team-label authorization (not granted to any non-admin role by default)

```yaml
# Example: allow the namespace-sync automation to assign team=checkout
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata: {name: assign-team-checkout}
rules:
- apiGroups: [admissionregistration.k8s.io]
  resources: [namespaceteams]
  resourceNames: [checkout]
  verbs: [assign]
```

## kubectl

| Command | Effect |
|---|---|
| `kubectl create nvwc NAME -n NS (--url=URL \| --service=[NS/]NAME[:PORT][/PATH]) --rule=GROUPS/VERSIONS/RESOURCES:OPS ... [--scope=Namespace\|Team] [--failure-policy=Fail\|Ignore] [--timeout=10s] [--credential=[NS/]SECRET:KEY] [--webhook-name=NAME] [--ca-bundle-file=F]` | Creates one config with one webhook. `nmwc` takes the same flags plus `--reinvocation-policy`. |
| `kubectl admission pause -n NS (nvwc\|nmwc)/NAME --for=DURATION` | Sets `admission.k8s.io/paused-until` to now+DURATION (≤ 30m). Prints `<kind>/<name> paused until <time>`. A bare NAME is resolved across both kinds; if it exists in both, the command errors with `ambiguous name; use nvwc/NAME or nmwc/NAME`. |
| `kubectl admission resume -n NS (nvwc\|nmwc)/NAME` | Removes the annotation. |
| `kubectl admission coverage -n NS [-o yaml\|json]` | Creates a `NamespacedWebhookCoverageReview` and prints a table: `KIND NAMESPACE NAME WEBHOOKS SCOPE PAUSED-UNTIL`. |
| `kubectl describe nvwc\|nmwc NAME -n NS` | Shows webhooks, destinations (never credential values), scope, pause, covered namespaces, last call, last error, conditions and events. |
