---
title: Configure Secret Sharing
content_type: task
weight: 20
---

<!-- overview -->

{{< feature-state feature_gate_name="CrossNamespaceSecretSharing" >}}

This page is for cluster operators.

<!-- steps -->

## Enable secret sharing

1. Set `--feature-gates=CrossNamespaceSecretSharing=true` on kube-apiserver and
   kube-controller-manager.
2. Set `--runtime-config=sharing.k8s.io/v1alpha1=true` on kube-apiserver.
3. Run kube-controller-manager with `--use-service-account-credentials`. This is required for
   connected clusters and recommended otherwise.

Set the following flags to the same values on both components. If they differ, deliveries follow
kube-controller-manager.

| Flag | Default |
|---|---|
| `--secret-sharing-excluded-namespaces` | `kube-system,kube-public,kube-node-lease` |
| `--secret-sharing-push-namespaces` | none |
| `--secret-sharing-trusted-namespace-labels` | `kubernetes.io/metadata.name` |

kube-controller-manager also has `--concurrent-secret-sharing-syncs` (default 50) and
`--secret-sharing-remote-refresh-period` (default 60s).

Excluded namespaces are never matched by a selector and never receive pushed copies. They can
still import a Secret if the export lists them by name.

## Choose trusted labels

An export can select consumers by namespace label. Whoever can set such a label decides who gets
the Secret. Therefore, only label keys that you list in
`--secret-sharing-trusted-namespace-labels` can be used.

Only trust a label key if consuming teams cannot set it. In many clusters, teams may update their
own namespace, or automation copies labels from a request. If that is the case, restrict the key
with an admission policy first, for example:

```yaml
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata:
  name: restrict-tier-label
spec:
  matchConstraints:
    resourceRules:
    - apiGroups: [""]
      apiVersions: ["v1"]
      operations: ["CREATE", "UPDATE"]
      resources: ["namespaces"]
  variables:
  - name: tier
    expression: "object.metadata.?labels[?'example.com/tier'].orValue('')"
  - name: oldTier
    expression: "oldObject == null ? '' : oldObject.metadata.?labels[?'example.com/tier'].orValue('')"
  validations:
  - expression: "variables.tier == variables.oldTier || authorizer.group('').resource('namespaces').check('set-tier').allowed()"
    message: "You are not allowed to set the label example.com/tier."
```

If you remove a key from the flag, exports that use it stop matching namespaces and report
`SelectorKeyNotTrusted`.

## Choose namespaces for push

Exports with `distribution: Push` write into namespaces without asking for each copy. Only list a
namespace in `--secret-sharing-push-namespaces` if everybody who can create SecretExports there is
trusted by the whole cluster, typically because it belongs to the platform team.

A namespace receives pushed copies only if it has the label
`sharing.k8s.io/accept-push: "true"`. The label is consent, not authorization, so consuming teams
may set it themselves.

## Migrate from a replicator

Tools that replicate Secrets often keep one copy in every namespace, such as a pull secret. You
can take these copies over without deleting them:

1. Stop the replicator, but keep its copies. Two tools that maintain the same object would
   overwrite each other's changes.
2. Designate the namespace of the original as a push source, and label the consuming namespaces
   with `sharing.k8s.io/accept-push=true`.
3. Create the export:

   ```shell
   kubectl -n platform create secretexport registry-pull --secret=registry-pull \
     --to-all-namespaces --push --adopt
   ```

4. Check the export with `kubectl describe secretexport`. Copies that could not be adopted are
   listed with the reason `Conflict`, for example because they are immutable or have another type.
5. Remove the replicator, together with its annotations.

Adopted copies keep their UID and are kept if the export is deleted.

## Audit policy

The API server records requests, but values of Secrets must not get into the audit log. If you
have your own audit policy that logs bodies (`Request` or `RequestResponse`), add the
subresource `shareddata` to the rule that limits Secrets, before any rule that matches all
resources:

```yaml
- level: Metadata
  resources:
  - group: ""
    resources: ["secrets", "configmaps", "serviceaccounts/token"]
  - group: "sharing.k8s.io"
    resources: ["secretexports/shareddata"]
```

## Monitor secret sharing

kube-controller-manager has these metrics. None of them has the names of Secrets as a label.

| Metric | Use |
|---|---|
| `secret_sharing_controller_syncs_total` | Attempts by `mode` and `reason`. Alert on an increase of `InternalError`. |
| `secret_sharing_controller_delivery_latency_seconds` | Time from a change to the updated copy. |
| `secret_sharing_controller_sync_duration_seconds` | Time of one attempt. |
| `secret_sharing_controller_remote_fetches_total` | Requests to connected clusters by `peer` and `result`. |
| `secret_sharing_controller_export_consumers` | Recipients by the `namespace` of the export. Those with `listed="false"` still have a value that was not meant for them anymore. |

## Disable secret sharing

When the feature is disabled:

- All copies remain and pods can use them, but they are not updated anymore.
- Secrets that are rotated in the meantime get outdated copies.
- Existing SecretExports and SecretImports remain in etcd, but are not served.
- The flags are still accepted.

When it is enabled again, each consumer is checked before anything is written.

{{< note >}}
If only the controller is off, for example because the feature gate is disabled for
kube-controller-manager but not for kube-apiserver, the finalizer
`sharing.k8s.io/release-target` keeps deleted SecretImports, and namespaces that contain them,
from going away. Either disable the feature on both components, or remove the finalizer by hand.
In the latter case the copy remains and has to be deleted by hand, too.
{{< /note >}}

Before you downgrade to a version without the feature, delete all objects of the group
`sharing.k8s.io`, unless you want to keep the copies.
