# Contract: kubectl

## `kubectl create workloadidentityfederation`

```text
kubectl create workloadidentityfederation NAME \
  --issuer=<github|gitlab|https-url> \
  --service-account=NAME [--service-account-namespace=NS] \
  --subject=S [--subject=S ...] \
  [--audience=A ...] [--dry-run=none|client|server] [-o FORMAT] [--field-manager=...]
```

Alias: `kubectl create wif`.

| Flag | Required | Behavior |
|------|----------|----------|
| `--issuer` | yes | `github` → `https://token.actions.githubusercontent.com`; `gitlab` → `https://gitlab.com`; otherwise must be an absolute `https` URL |
| `--service-account` | yes | `spec.serviceAccountRef.name` |
| `--service-account-namespace` | no | `spec.serviceAccountRef.namespace` |
| `--subject` | yes, repeatable | `spec.subjects` |
| `--audience` | no, repeatable | `spec.audiences` |

Client-side errors (before any request, exit code 1):

- no `--subject`: `error: at least one --subject is required (exact subject, or a prefix ending in "*")`
- missing `--issuer`: `error: --issuer is required: github, gitlab, or an https:// URL`
- bad issuer: `error: --issuer "<v>" is not github, gitlab, or an https:// URL`
- missing `--service-account`: `error: --service-account is required`

## `kubectl get wif`

Printer columns (`pkg/printers/internalversion/printers.go`):

| Column | Source |
|--------|--------|
| NAME | `metadata.name` |
| ISSUER | `spec.issuer.url` |
| SERVICEACCOUNT | `<effective-namespace>/<name>` |
| READY | `IssuerReady` and `ServiceAccountFound` both `True` → `True`, else `False`/`Unknown` |
| AGE | creation timestamp |

`-o wide` adds SUBJECTS (first 3, then `+N more`) and AUDIENCES (or `<cluster default>`).

## `kubectl describe wif NAME`

Sections: Name/Namespace/Labels/Annotations; Issuer (URL, Discovery URL, Certificate Authority: `<set>`/`<none>` — CA contents not printed); Audiences; Subjects; Service Account; Claim Validation Rules; Claim Mappings; Conditions table (Type, Status, Reason, Message, Last Transition); Recent Subjects table (Subject, Last Seen); Events.

## `kubectl auth whoami`

Unchanged; existing `Extra: authentication.k8s.io/federation` row shows `<ns>/<name>`.
