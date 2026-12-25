# Contract: Permissions and shared credentials

## Built-in roles (gate on)

| Role | Resources | Verbs |
|---|---|---|
| `system:aggregate-to-admin` | both kinds | create, update, patch, delete |
| `system:aggregate-to-view` | both kinds and `/status` | get, list, watch |

`edit` gains nothing beyond `view`. No built-in namespace role gets `/status` writes, `deletecollection` or `webhookteams`.

## Team coverage grant

Issued once per team by the platform. It must be bound with a ClusterRoleBinding; the check is cluster-scoped, so a RoleBinding has no effect.

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata: {name: cover-team-payments}
rules:
- apiGroups: ["admissionregistration.k8s.io"]
  resources: ["webhookteams"]      # virtual resource
  resourceNames: ["payments"]      # team label value
  verbs: ["cover"]
```

## Shared credential declaration

On the Secret, set by its publisher:

```yaml
metadata:
  annotations:
    admission.k8s.io/webhook-credential-policy: |
      {"namespaces": ["claims-prod"],
       "teams": ["claims"],
       "urlPrefixes": ["https://policy.vendor.example/v1/"],
       "caKey": "ca.crt"}
```

| Key | Rule |
|---|---|
| `namespaces`, `teams` | at least one entry in total; exact match, no wildcards |
| `urlPrefixes` | at least one; `https`; no user info, query or fragment |
| `caKey` | optional Secret data key with PEM roots; system roots otherwise |

A use is approved when (`home` is in `namespaces`, or `authorizedTeam` is in `teams` and equals the home namespace's current label) **and** the destination is under a prefix. Unknown keys or invalid JSON approve nothing. `teams` matching applies whatever the webhook's `scope`.

Prefix `https://h/v1/` matches `https://h/v1/x`, not `https://h/v1`, `https://h/v10`, `https://h:8443/v1/x` or `https://h/v1/%2e%2e/x`.
