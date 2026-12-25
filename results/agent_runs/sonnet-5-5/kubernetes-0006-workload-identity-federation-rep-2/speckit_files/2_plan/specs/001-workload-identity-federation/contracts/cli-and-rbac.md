# Contract: kubectl and default RBAC

## `kubectl create workloadidentityfederation NAME` (alias `wif`)

```text
kubectl create wif NAME --issuer=github|gitlab|URL --service-account=[NAMESPACE/]NAME \
  [--subject=S ...] [--audience=A ...] [--dry-run=client|server] [-o yaml]
```

- `--issuer` and `--service-account` are required. `--subject` is required at least once, with an error that mentions `*`.
- `github` → `https://token.actions.githubusercontent.com`; `gitlab` → `https://gitlab.com`; anything else is used as the URL.
- `NAMESPACE/NAME` fills `serviceAccountRef.namespace`; the output notes the consent annotation needed when it differs from `-n`.

## `kubectl describe wif NAME`

Prints metadata, spec (issuer, audiences, subjects, ServiceAccount ref, mappings, rules), conditions (type, status, reason, message) and recent subjects with last-seen.

## `kubectl auth whoami`

Unchanged; shows `authentication.k8s.io/federation` and `authentication.kubernetes.io/credential-id` in extra.

## Default roles (bootstrap policy)

| Role | Resource | Verbs |
|------|----------|-------|
| `admin` | `authentication.k8s.io/workloadidentityfederations` | create, update, patch, delete, get, list, watch |
| `edit`, `view` | same | get, list, watch |
| `admin`, `edit`, `view` | `workloadidentityfederations/status` | get |

`edit` gains no write verbs (FR-028). Golden fixtures in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/` are regenerated, not hand-edited.
