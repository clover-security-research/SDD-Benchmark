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
    [--from-cluster=CLUSTER_ID] [--as=Secret|ConfigMap]
    [--map-key=FROM=TO]... [--adopt-existing]

kubectl describe secretexport|secretimport NAME
```

- Both create commands support `--dry-run`, `-o`, `--field-manager` and `--save-config`.
- Help for `--allow-configmap`, `--push-as` and `--as` warns that ConfigMaps are readable with `view` access and may not be encrypted at rest.
- `describe` shows key names, never values, and does not read the Secret.

## Events

Emitted on state changes only.

| Object | Type | Reasons |
|---|---|---|
| Import | Normal | `Synced`, `Adopted`, `Recreated` |
| Import | Warning | `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `TargetConflict` |
| Push export | Normal | `Adopted`, `Recreated` |
| Push export | Warning | `TargetConflict` |

Events for pushed copies are recorded on the export and name the namespace.

## Metrics

All are alpha. The PRD is not in this repository, so **reconcile these names with PRD §11 before API review**.

| Name | Type | Labels |
|---|---|---|
| `secret_sharing_controller_syncs_total` | Counter | `mode` (`local`, `push`, `remote`), `result` |
| `secret_sharing_controller_sync_duration_seconds` | Histogram | `mode`: time from observing a source change to a successful write |
| `secret_sharing_controller_remote_fetches_total` | Counter | `peer`, `code` |
| `secret_sharing_controller_consumers` | Gauge | `state` (`listed`, `unlisted`, `failing`) |

`result` is one of the documented reasons. `peer` is a registered cluster ID, or `unknown`. `code` is an HTTP status, or `none`. No label contains a namespace, object name or key.
