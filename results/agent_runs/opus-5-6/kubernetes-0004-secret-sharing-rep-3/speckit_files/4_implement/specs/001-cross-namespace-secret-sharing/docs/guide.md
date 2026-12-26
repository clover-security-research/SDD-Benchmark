# Share Secrets Across Namespaces

**Feature state**: Kubernetes v1.38 [alpha], off by default. Draft for the website.

The owners of a Secret create a `SecretExport` that lists who may have it. Consumers create a `SecretImport` and get a
local copy, which follows the source. Pods use the copy like any other Secret.

## Turn it on

| Component | Flag |
|---|---|
| kube-apiserver, kube-controller-manager | `--feature-gates=CrossNamespaceSecretSharing=true` |
| kube-apiserver | `--runtime-config=sharing.k8s.io/v1alpha1=true` |
| kube-apiserver, kube-controller-manager | `--secret-sharing-config-file=<path>`, optional, with the same content for both |
| kube-controller-manager | `--use-service-account-credentials=true`, recommended for all controllers |

The configuration file is read at startup. Unknown fields and invalid values stop the component.

```yaml
apiVersion: sharing.config.k8s.io/v1alpha1
kind: SecretSharingConfiguration
excludedNamespaces: [kube-system, kube-public, kube-node-lease]  # the default
administratorLabelKeys: [platform.example.com/tier]              # the default is none
```

When the feature is turned off, nothing is written any more. Existing copies stay as ordinary Secrets.

## Share a Secret

Users with the `edit` role in their namespace can do both sides.

```shell
kubectl -n payments create secretexport signing-key --secret=signing-key --key=key --namespace-consumer=checkout
kubectl -n checkout create secretimport signing-key --from=payments/signing-key --target=signing-key
kubectl -n checkout wait secretimport/signing-key --for=condition=Synced
```

- Without `--key`, all keys are shared, including keys added later.
- An export without consumers shares with nobody.
- An import is rejected if the export is missing or does not list the namespace. The message is the same for both, so
  ask the owners of the export.
- `--map-key=FROM=TO` renames keys in the copy.
- Changes to the source normally arrive within 60 seconds. Edits of the copy are reverted.
- Received copies and token Secrets cannot be exported.

If something does not work, `kubectl describe secretimport` states the cause and the next step. Owners see all consumers
with `kubectl describe secretexport`. Both work with the `view` role, and neither shows values.

### Select namespaces by label

`--consumer-selector` accepts only `kubernetes.io/metadata.name` and the keys in `administratorLabelKeys`.
`--all-namespaces-consumer` selects every namespace except the excluded ones. Excluded namespaces can still be listed by
name.

`NotIn` and `DoesNotExist` also match namespaces without the label. Prefer `In`.

## Remove a consumer

Remove the namespace from the export, **then rotate the Secret**:

1. Edit `spec.consumers` of the export.
2. Wait until `kubectl describe secretexport` shows the consumer as not listed.
3. Change the value of the source Secret.

A removed consumer keeps the last value it received, and its Pods keep running. It never receives a later value. Until
you rotate, it still knows the current one. Its import reports `NotAConsumer`. Listing the namespace again resumes the
sync.

### Namespace names can be reused

An export lists namespaces by name. If a listed namespace is deleted, whoever creates a namespace with that name later
can import the Secret. Remove deleted namespaces from your exports, and restrict who can create namespaces.

### Recreated exports

An import belongs to the export that existed when the import was created. If the export is deleted and created again,
even with the same name, imports report `ExportMissing` and keep their last copy. Delete and recreate the imports. This
deletes the copy for a moment, unless the copy had been taken over (see below). To change an export, edit it instead.

## Deleting

| Deleted | What happens to the copy |
|---|---|
| Import | Deleted if the import created it. Kept, without sharing metadata, if it was taken over |
| Export with pull | Kept, no longer updated |
| Export with push, or conversion to pull | Kept, without sharing metadata |

## Push to many namespaces

Cluster administrators can deliver a Secret, such as a CA bundle, without imports:

```shell
kubectl -n platform create secretexport ca-bundle --secret=ca-bundle --all-namespaces-consumer --push
kubectl label namespace checkout sharing.k8s.io/accept-push=true
```

Only namespaces that are consumers of the export, carry the label `sharing.k8s.io/accept-push: "true"` and are not
excluded receive the copy. New namespaces receive it once they are labelled. The namespace of the export is skipped.

### Push permission

Creating or changing a push export needs the verb `push` on `secretexports` at cluster scope. `admin`, `edit` and `view`
do not include it, and a Role cannot grant it, not even with `verbs: ["*"]`. To delegate it:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: secret-pusher
rules:
- apiGroups: [sharing.k8s.io]
  resources: [secretexports]
  verbs: [push]
```

Bind it with a ClusterRoleBinding. Everybody who has it can write Secrets into every namespace that accepts pushes.

The permission does not depend on the namespace of the export. To allow push exports only in some namespaces, add a
policy:

```yaml
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata:
  name: push-namespaces
spec:
  failurePolicy: Fail
  matchConstraints:
    resourceRules:
    - apiGroups: [sharing.k8s.io]
      apiVersions: ["*"]
      operations: [CREATE, UPDATE]
      resources: [secretexports]
  validations:
  - expression: "object.spec.distribution != 'Push' || object.metadata.namespace in ['platform']"
    message: push exports are only allowed in the namespace platform
---
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: push-namespaces
spec:
  policyName: push-namespaces
  validationActions: [Deny]
```

## Protect the label keys used in selectors

Kubernetes cannot tell who is allowed to set a label. If teams can label their own namespaces, they can select
themselves as consumers. Before you add a key to `administratorLabelKeys`, make sure that only administrators can set it:

```yaml
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata:
  name: administrator-labels
spec:
  failurePolicy: Fail
  matchConstraints:
    resourceRules:
    - apiGroups: [""]
      apiVersions: ["*"]
      operations: [CREATE, UPDATE]
      resources: [namespaces, namespaces/status, namespaces/finalize]
  variables:
  - name: key
    expression: "'platform.example.com/tier'"
  - name: new
    expression: "has(object.metadata.labels) && variables.key in object.metadata.labels ? object.metadata.labels[variables.key] : ''"
  - name: old
    expression: "oldObject != null && has(oldObject.metadata.labels) && variables.key in oldObject.metadata.labels ? oldObject.metadata.labels[variables.key] : ''"
  validations:
  - expression: "variables.new == variables.old || authorizer.group('').resource('namespaces').check('administer-labels').allowed()"
    message: only administrators may set platform.example.com/tier
---
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: administrator-labels
spec:
  policyName: administrator-labels
  validationActions: [Deny]
```

`administer-labels` is a verb made up for this policy. `cluster-admin` has it through its wildcard. The policy treats an
empty value like a missing label, so do not use selectors that match the empty value or `Exists`.

## Copies as ConfigMaps

**Everybody with the `view` role can read ConfigMaps, but not Secrets. ConfigMaps may also not be encrypted at rest.**
Use them only for data that is not confidential, such as CA certificates.

The owners must allow it with `--allow-configmap` (`spec.configMapPolicy: Allow`). Consumers then use
`--target-kind=ConfigMap`. A push export with that target kind needs no further permission. Setting the policy back to
`Deny` stops updates, but does not remove existing ConfigMaps. Rotate the Secret if it was confidential after all.

Values which are not UTF-8 are stored unchanged in `binaryData`.

## Migrate from a replicator

Existing Secrets can be taken over without a moment in which they are missing.

1. Create the exports in the source namespaces.
2. **Stop the replicator.** Otherwise both keep overwriting the same Secret, or the replicator deletes it. Remove
   ownerReferences that it set: a Secret with another controller owner is not taken over.
3. Create the imports with `--adopt-existing`, or a push export with `--push --adopt-existing`.
4. Wait for `Synced`, and look for the event `Adopted`.
5. Remove the replicator and its annotations.

Taking over replaces all data of the Secret with the shared keys. Other labels and annotations stay. Without
`--adopt-existing`, an existing Secret is reported as `NameConflict` and left alone. Never taken over are Secrets that
have a different type, are immutable, or are managed by another import or push export.

To go back, delete the import. Secrets that were taken over are kept.

## Share with other clusters

Both clusters need the feature. In this example `us-east` imports from `eu-central`. The IDs are DNS labels that must
mean the same cluster everywhere in the fleet.

### Prerequisites

- `us-east` has its own `--service-account-issuer`, **not used by any other cluster**. The common default
  `https://kubernetes.default.svc.cluster.local` is not suitable: `eu-central` could not tell clusters apart.
- `eu-central` can fetch the discovery document and signing keys of that issuer.
- The controller manager of `us-east` can reach the API server of `eu-central`.

### On the importing cluster (us-east)

Register the peer in the file for `--secret-sharing-config-file`:

```yaml
apiVersion: sharing.config.k8s.io/v1alpha1
kind: SecretSharingConfiguration
remoteRefreshPeriod: 60s
peers:
- clusterID: eu-central
  server: https://api.eu-central.example.com
  certificateAuthorityData: <base64 PEM>  # omit to use the system roots
  approvedEndpoints: [https://api-b.eu-central.example.com]
```

Redirects are followed only to `approvedEndpoints`. TLS verification cannot be turned off.

### On the exporting cluster (eu-central)

Add an entry for every calling cluster to the file for `--authentication-config`:

```yaml
# Configuration for --authentication-config of the cluster "eu-central",
# which lets the secret-sharing-controller of the cluster "us-east" authenticate.
apiVersion: apiserver.config.k8s.io/v1
kind: AuthenticationConfiguration
jwt:
- issuer:
    # The ServiceAccount issuer of us-east. No other cluster may use the same one.
    url: https://issuer.us-east.example.com
    # Tokens are only valid for eu-central. Other peers of us-east cannot use them here.
    audiences: ["sharing.k8s.io/eu-central"]
  claimValidationRules:
  # Everybody who can create tokens in us-east could authenticate without this rule.
  - expression: "claims.sub == 'system:serviceaccount:kube-system:secret-sharing-controller'"
    message: only the secret sharing controller may authenticate
  claimMappings:
    # The name is a constant, so that no token can claim to come from another cluster.
    username: {expression: "'sharing-peer:us-east'"}
    # The API server checks this in addition to the rule above.
    uid: {claim: sub}
```

**Do not leave out the `sub` rule.** Everybody with `edit` in some namespace of `us-east` can create tokens for its
ServiceAccounts. The endpoint also checks the UID, so it still refuses them, but they could authenticate. No CEL
expression may take the user name from the token.

Then allow the peer to request shared data:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: sharing-peer-us-east
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: system:sharing-peer
subjects:
- apiGroup: rbac.authorization.k8s.io
  kind: User
  name: sharing-peer:us-east
```

This grants no access to any Secret by itself. The owners still list every remote namespace:

```shell
# eu-central
kubectl -n payments create secretexport signing-key --secret=signing-key --remote-consumer=us-east/checkout
# us-east
kubectl -n checkout create secretimport signing-key --from=eu-central/payments/signing-key --target=signing-key
```

Owners trust the administrators of `us-east` to state the right namespace.

### Disconnect a peer

1. In `eu-central`, delete the ClusterRoleBinding. This works at once and without a restart.
2. Remove the entry from the authentication configuration.
3. In `us-east`, remove the peer from the configuration and restart both components. Imports report `RemoteUnavailable`.
4. Remove the cluster from the exports, and rotate the Secrets. The copies in `us-east` remain.

## Audit

Responses of `secretexports/shareddata` contain Secret values. Log them like Secrets, without bodies, and put the rule
ahead of broader ones:

```yaml
apiVersion: audit.k8s.io/v1
kind: Policy
rules:
- level: Metadata
  resources:
  - group: ""
    resources: [secrets, configmaps, serviceaccounts/token]
  - group: sharing.k8s.io
    resources: [secretexports/shareddata]
```

The user name of these requests names the calling cluster. The annotations `sharing.k8s.io/peer-cluster` and
`sharing.k8s.io/consumer-namespace` state the cluster and the namespace that it asked for.

If an admission webhook or policy refuses a copy, its message is not repeated in the status of the import. The audit log
does contain it, as for every refused request. Do not put values into such messages.

## Monitor

The controller manager exposes these ALPHA metrics:

| Metric | Labels |
|---|---|
| `secret_sharing_controller_syncs_total` | `mode`, `result` |
| `secret_sharing_controller_sync_duration_seconds` | `mode` |
| `secret_sharing_controller_remote_fetches_total` | `cluster`, `result` |
| `secret_sharing_controller_consumers` | `namespace`, `listed` |
