# Contract: configuration, kubectl, events and metrics

## Enabling

- kube-apiserver: `--feature-gates=CrossNamespaceSecretSharing=true` and `--runtime-config=sharing.k8s.io/v1alpha1=true`
- kube-controller-manager: `--feature-gates=CrossNamespaceSecretSharing=true`

The `SecretSharing` admission plugin is on by default and does nothing while the gate is off. Do not disable it while the feature is in use.

## kube-controller-manager flags

| Flag | Default |
|---|---|
| `--secret-sharing-excluded-namespaces` | `kube-system,kube-public,kube-node-lease` |
| `--secret-sharing-trusted-selector-labels` | `kubernetes.io/metadata.name` |
| `--secret-sharing-push-source-namespaces` | empty |
| `--secret-sharing-peers-config-file` | empty |
| `--secret-sharing-remote-sync-period` | `60s` (minimum `10s`) |
| `--concurrent-secret-sharing-syncs` | `20` |

Changes take effect on restart.

## Peer registration file

```yaml
apiVersion: kubecontrollermanager.config.k8s.io/v1alpha1
kind: SecretSharingPeersConfiguration
peers:
- clusterID: eu-central
  server: https://api.eu-central.example.com:6443
  certificateAuthorityData: <base64 PEM>
  approvedRedirectEndpoints:
  - https://api-b.eu-central.example.com:6443
```

Startup fails with the offending field if:

- a field is unknown, or a cluster ID is duplicated or not a DNS label;
- a URL is not `https`, or has credentials, a query or a fragment;
- the trust roots are missing or unparseable;
- `--use-service-account-credentials` is not enabled.

## Admission configuration

Set these to the same values as the matching controller flags. The controller's values decide delivery.

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: SecretSharing
  configuration:
    apiVersion: secretsharing.admission.k8s.io/v1alpha1
    kind: Configuration
    excludedNamespaces: ["kube-system", "kube-public", "kube-node-lease"]
    trustedSelectorLabels: ["kubernetes.io/metadata.name"]
```

## Serving a peer

On the serving cluster (`eu-central`), trust the consuming cluster (`eu-west`):

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AuthenticationConfiguration
jwt:
- issuer:
    url: https://oidc.eu-west.example.com
    audiences: ["sharing.k8s.io/peer/eu-central"]
  claimValidationRules:
  - claim: sub
    requiredValue: system:serviceaccount:kube-system:secret-sharing-controller
  claimMappings:
    username:
      claim: sub
      prefix: "secret-sharing-peer:eu-west:"
    groups:
      expression: "'system:secret-sharing-peers'"
```

- The audience must be the **serving** cluster's ID; the prefix must be the **calling** cluster's ID.
- The endpoint checks the subject itself, so removing the validation rule does not admit other ServiceAccounts.
- Issuer URLs must be unique across clusters. The API server accepts one `jwt` entry per issuer.

## kubectl

```text
kubectl create secretexport NAME --secret=NAME [--key=KEY]...
    [--to-namespace=NS]... [--to-namespace-selector=SELECTOR | --to-all-namespaces]
    [--to-peer=CLUSTER_ID:NS]... [--allow-configmap]
    [--push [--push-target=NAME] [--push-as=Secret|ConfigMap] [--adopt-existing]]

kubectl create secretimport NAME --from=NAMESPACE/NAME --target=NAME
    [--from-cluster=CLUSTER_ID] [--target-as=Secret|ConfigMap]
    [--map-key=FROM=TO]... [--adopt-existing]

kubectl describe secretexport|secretimport NAME
```

- Both create commands support `--dry-run`, `-o`, `--field-manager` and `--save-config`.
- `--target-as` is not called `--as`, because that is the global kubectl flag for impersonation.
- Help for `--allow-configmap`, `--push-as` and `--target-as` warns that ConfigMaps are readable with `view` access and may not be encrypted at rest.
- `describe` shows key names, never values, and does not read the Secret.

## Events

Emitted on state changes only.

| Object | Type | Reasons |
|---|---|---|
| Import | Normal | `Synced`, `Adopted`, `Recreated` |
| Import | Warning | `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `TargetConflict` |
| Push export | Normal | `Adopted`, `Recreated` |
| Push export | Warning | `TargetConflict` |

`Recreated` is emitted when a copy is replaced because its type changed, and when a copy that someone deleted is created again.

Events for pushed copies are recorded on the export and name the namespace.

## Metrics

All are alpha. The PRD is not in this repository, so **reconcile these names with PRD §11 before API review**.

| Name | Type | Labels |
|---|---|---|
| `secret_sharing_controller_syncs_total` | Counter | `mode` (`local`, `push`, `remote`), `result` |
| `secret_sharing_controller_sync_duration_seconds` | Histogram | `mode`: time from observing a source change to a successful write |
| `secret_sharing_controller_remote_fetches_total` | Counter | `peer`, `code` |
| `secret_sharing_controller_consumers` | Gauge | `state` (`listed`, `unlisted`, `failing`) |

`result` is one of the documented reasons, or `Error` for a local failure that is retried. Failing consumers are also counted as `listed`. `peer` is a registered cluster ID, or `unknown`. `code` is an HTTP status, or `none`. No label contains a namespace, object name or key.

## Logs

The components of this feature never log shared values, peer credentials or text returned by a peer. client-go logs request and response bodies of every component at verbosity 8 and above. Do not run kube-controller-manager at that level in production.

## Operator guide

This is the source material for the page in `kubernetes/website` (FR-047).

### Setting up a peer

1. On the serving cluster, add the calling cluster's issuer to the `AuthenticationConfiguration`, as shown under [Serving a peer](#serving-a-peer). Keep the `sub` rule: it is what limits the trust to the secret-sharing-controller of the peer.
2. Make sure no other authenticator can issue usernames that start with `secret-sharing-peer:`.
3. On the calling cluster, run kube-controller-manager with `--use-service-account-credentials` and a [peer registration file](#peer-registration-file).
4. An owner on the serving cluster lists the cluster ID and namespace in `spec.remoteConsumers`. The operator's trust alone shares nothing.

Users can only name a registered cluster ID. They cannot choose a server.

### Choosing trustworthy selector labels

A label key belongs in `--secret-sharing-trusted-selector-labels` only if namespace users cannot set it. Anyone who can create or label a namespace with a trusted key can receive every Secret that is shared by that label.

- `kubernetes.io/metadata.name` is safe, because the API server sets it.
- For any other key, enforce with an admission policy who may set it, on creation **and** on update, before you trust it.
- Set the same keys in the admission configuration of kube-apiserver.

### Choosing push sources

A push writes into every namespace that opts in and is listed. Designate only namespaces in which every user with `edit` access may write Secrets to all of those namespaces, such as the namespace of the platform team. Set `sharing.k8s.io/accept-push: "true"` only in namespaces that should receive such copies.

### Ending a consumer's access

Removing a consumer stops updates. It does not delete the copy, and it cannot make anyone forget a value.

1. Remove the namespace from `spec.consumers`, or the peer from `spec.remoteConsumers`.
2. **Then** rotate the Secret. In the opposite order the consumer still receives the new value.
3. Check in the export's status that the namespace is shown with `listed: false`.
4. Revoke the old value where it is used.

Delivery is authorized again for each write, so a rotation after the removal never reaches the removed consumer.

### Retired namespace names

Consumers are identified by name. If a listed namespace is deleted, whoever creates a namespace with that name next can import the Secret. Remove the names of deleted namespaces from exports before the name can be used again. Peer namespaces have the same property, and you cannot see their deletion.

### ConfigMap copies

ConfigMaps are readable with `view` access and may not be encrypted at rest. Permit them (`configMapPolicy: Allow`) only for keys that are not confidential, such as CA certificates. The API requires the keys to be named, so that a private key that is added to the Secret later is not published.

### Migrating from a replicator

These steps take over existing copies in place, so that running Pods keep their mounts.

1. Create the exports, and wait until they are `Ready`.
2. Configure the replicator to stop managing one target, but not to delete it. If it deletes copies when its annotations or rules are removed, stop the replicator first.
3. Create the import with `--adopt-existing`, or push with `--push --adopt-existing`. Without adoption, the existing object is left unchanged and `TargetConflict` is reported.
4. Wait for `Synced`. The object keeps its UID, and gets the label `sharing.k8s.io/managed-by`. Its data is replaced by the shared keys.
5. Remove leftover annotations of the replicator, and continue with the next target. Uninstall the replicator last.

Two controllers that write the same object overwrite each other. If a copy changes back and forth, the replicator still manages it.

An object whose type differs from the source cannot be adopted, because the type of a Secret is immutable. Delete it, and let the import create a new one.

### Disabling the feature

Copies stay as ordinary objects, and stop being updated. Namespaces and imports can be deleted, because the feature sets no finalizers. The garbage collector keeps copies whose owner it cannot look up. The rules that the feature added to stored ClusterRoles also stay, but refer to an API that is no longer served.

If a namespace is deleted while the feature is off, its imports stay in etcd, and are active again when the feature is enabled and the namespace exists. Delete the imports before you disable the feature if you do not want that.
