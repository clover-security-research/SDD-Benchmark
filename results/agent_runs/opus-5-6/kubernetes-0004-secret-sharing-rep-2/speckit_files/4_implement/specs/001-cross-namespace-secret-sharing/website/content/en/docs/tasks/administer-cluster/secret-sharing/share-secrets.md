---
title: Share a Secret with Other Namespaces
content_type: task
weight: 10
---

<!-- overview -->

{{< feature-state feature_gate_name="CrossNamespaceSecretSharing" >}}

The owner of a Secret can share it with namespaces of their choice. Kubernetes maintains a copy
in each of them and updates all copies when the Secret is rotated.

- A **SecretExport** belongs to the owner of the Secret. It says which keys are shared and with
  whom.
- A **SecretImport** belongs to a consuming team. It says where the copy is stored.

Nothing is delivered unless the export lists the consumer. This is checked again before each
update.

{{< caution >}}
Removing a consumer stops updates. It cannot recall a value that was already delivered.
**Always rotate the Secret after you have removed a consumer.**
{{< /caution >}}

## {{% heading "prerequisites" %}}

{{< include "task-tutorial-prereqs.md" >}} {{< version-check >}}

A cluster operator must have [enabled secret sharing](/docs/tasks/administer-cluster/secret-sharing/configure-secret-sharing/).

<!-- steps -->

## Share a Secret

You need permission to `get` the Secret and to create SecretExports in its namespace.

```shell
kubectl -n payments create secretexport signing --secret=signing --key=key \
  --to-namespace=checkout --to-namespace=refunds
```

Without `--key`, all keys are shared, including those that are added later.

The names authorize whichever namespace has them. If the namespace `refunds` is deleted and
somebody else creates a new one with that name, the new one can import the Secret. Remove
consumers from the export before you delete their namespace.

The following cannot be shared: ServiceAccount token Secrets, bootstrap token Secrets, and
copies that are maintained by secret sharing.

## Use a shared Secret

You need permission to create, update and delete Secrets in your namespace, because the import
does that on your behalf.

```shell
kubectl -n checkout create secretimport signing --from=payments/signing
kubectl -n checkout wait secretimport/signing --for=condition=Synced
```

This is refused if the export does not exist or does not list your namespace. The message is
the same in both cases. Ask the owner of the export to add your namespace.

You can rename keys with `--map=FROM=TO`. Do not edit the copy, because changes to its data are
reverted. Labels and annotations that you add are kept.

### Take over an existing Secret

If a Secret with the name already exists, the import reports `Conflict` and leaves it alone.
With `--adopt`, its data is replaced in place. The object keeps its UID, so pods that use it are
not disturbed. Adopted Secrets are never deleted together with the import.

A Secret cannot be adopted if it is immutable, has a different type, or is managed by another
import or export that still exists.

### Create an import in a new namespace

Usually the owner must list a namespace before it can import. If namespaces are created by
automation, label a new one with `sharing.k8s.io/bootstrap-from: <namespace of the export>`.
For 15 minutes after its creation, imports from that namespace are accepted before the export
lists it. They report `AwaitingApproval` and receive nothing until the owner adds the namespace.

## Publish keys in ConfigMaps

Certificates of a CA are not confidential and are often expected in a ConfigMap. The owner
decides which keys may be stored there, since usually many more people can read ConfigMaps:

```shell
kubectl -n payments create secretexport tls --secret=tls --config-map-key=ca.crt --to-namespace=checkout
kubectl -n checkout create secretimport ca --from=payments/tls --target-kind=ConfigMap
```

Other keys are withheld. The import lists them in `status.withheldKeys`.

## Share a part of a TLS Secret

A copy has the same type as the source, and Secrets of the type `kubernetes.io/tls` must have
the keys `tls.crt` and `tls.key`. If you share only `tls.crt`, imports report
`SecretTypeKeysMissing`. Either let consumers store the certificate in a ConfigMap, or keep it in
a separate Secret of the type `Opaque`.

## Remove a consumer

1. Remove the namespace from `spec.consumers` of the export.
2. Rotate the Secret.
3. Check with `kubectl describe secretexport` who still has a copy. Recipients that are not listed
   anymore are shown until their copy is gone.

The import reports `NotAConsumer`, and its copy keeps the last value until the consuming team
deletes the import.

If you delete an export and create it again with the same name, existing imports remain bound to
the deleted one and report `ExportMissing`. The consuming teams must create them again.

## Find out why a copy is not up to date

`kubectl describe secretimport` shows the reason and what to do about it. Neither the status nor
events contain values.

| Reason | Meaning |
|---|---|
| `Synced` | The copy is up to date. |
| `AwaitingApproval` | The import was created in a new namespace, and the owner has not approved it yet. |
| `NotAConsumer` | The export does not list the namespace. For another cluster it can also mean that there is no such export. |
| `ExportMissing` | The export was deleted or replaced. |
| `SourceMissing`, `KeyMissing` | The Secret, or a key named by the export, does not exist. |
| `SourceNotShareable` | The Secret must not be shared because of its type, or because it is a copy itself. |
| `SecretTypeKeysMissing` | The shared keys are not sufficient for the type of the Secret. |
| `KeyMappingInvalid` | A key mapping names a key that is not shared, or two keys would get the same name. |
| `Conflict` | An object with the name of the target exists and cannot be used. |
| `RepresentationNotAllowed`, `RepresentationFailed` | No shared key may be stored in a ConfigMap, or a value is not valid UTF-8. |
| `PeerNotConfigured`, `RemoteUnavailable` | The other cluster is not connected or did not respond properly. |
| `InternalError` | A request in this cluster failed. It is retried. |

## Delete an import

The copy is deleted together with the import if it was created for it. With
`spec.target.deletionPolicy: Orphan` it is kept as an ordinary Secret.

An import has the finalizer `sharing.k8s.io/release-target`. See
[Disable secret sharing](/docs/tasks/administer-cluster/secret-sharing/configure-secret-sharing/#disable-secret-sharing)
if an import cannot be deleted because of it.

## Import from another cluster

If a cluster operator has [connected the clusters](/docs/tasks/administer-cluster/secret-sharing/connect-clusters/),
the owner can list namespaces of the other cluster:

```shell
kubectl -n payments create secretexport signing --secret=signing --to-remote=us-east:checkout
```

and a team in the cluster `us-east` can import it:

```shell
kubectl -n checkout create secretimport signing --from=payments/signing --from-cluster=eu-central
```

Changes arrive within two minutes with the default settings.
