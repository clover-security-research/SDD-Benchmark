# Contract: Authorization

## Resource permissions (FR-052)

| Resource (`admissionregistration.k8s.io`) | Scope | Who needs write |
|---|---|---|
| `imageverificationpolicies` | cluster | platform security engineer, cluster operator |
| `clusterimageverificationpolicybindings` | cluster | cluster operator |
| `clusterimagetrustbundles` | cluster | cluster operator |
| `imageverificationpolicybindings` | namespace | namespace owner (where granted) |
| `imagetrustbundles` | namespace | namespace owner (where granted) |

No bootstrap ClusterRole is changed at Alpha. The built-in `admin`/`edit` roles do not include the namespaced kinds; operators grant them explicitly.

## Exemption permission (FR-044)

| Attribute | Value |
|---|---|
| Verb | `exempt` |
| API group | `admissionregistration.k8s.io` |
| Resource | `imageverificationexemptions` (virtual; not served) |
| Resource name | name of the Namespace being written |
| Namespace | empty (cluster-scoped check) |

Checked by the admission plugin on Namespace CREATE and UPDATE when the value of `image-verification.k8s.io/skip` in the new object differs from the old object (absent counts as a distinct value). The requester must also pass ordinary authorization for the Namespace write.

Refusal: HTTP 403

```text
namespaces "<name>" is forbidden: changing annotation "image-verification.k8s.io/skip" requires permission to "exempt" resource "imageverificationexemptions" in API group "admissionregistration.k8s.io"
```

Example grant for one namespace:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata: {name: image-verification-exempt-team-a}
rules:
- apiGroups: [admissionregistration.k8s.io]
  resources: [imageverificationexemptions]
  verbs: [exempt]
  resourceNames: [team-a]
```

Notes:

- A ClusterRole granting `*` verbs on core `namespaces` does not grant this. A ClusterRole granting `*` on `*` in all API groups (cluster-admin) does.
- A RoleBinding cannot grant it, because the check is cluster-scoped.

## Access the plugin itself uses

Performed with the API server's loopback identity; no new RBAC objects.

| Object | Access | Purpose |
|---|---|---|
| Five new kinds, Namespaces, ServiceAccounts | informers (list/watch) | selection, exemption, pull-secret discovery |
| Secrets | `get`, only names in the Pod's `imagePullSecrets` or its ServiceAccount's, only in the Pod's namespace | registry credentials (FR-034) |
| ConfigMaps | `get`, only the one named by a usable `paramRef` | parameter keys |

A Pod author can already reference these Secrets for image pulls; the plugin reads no Secret a Pod in that namespace could not name.
