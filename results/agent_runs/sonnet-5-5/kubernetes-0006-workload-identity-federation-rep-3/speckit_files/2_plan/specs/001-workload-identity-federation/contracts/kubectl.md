# Contract: kubectl

```text
kubectl create workloadidentityfederation NAME --issuer=github|gitlab|URL --service-account=NAME[,ns/NAME]
    [--subject=S]... [--audience=A]... [--dry-run=client|server] [-o ...]
```

- Alias `wif`. Generator in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go`,
  registered in `create.go`.
- `--issuer=github` ⇒ `https://token.actions.githubusercontent.com`; `gitlab` ⇒ `https://gitlab.com`;
  any other value is taken as an `https` URL.
- `--service-account` accepts `name` or `namespace/name`.
- `--subject` required with `github`/`gitlab`; error: `--subject is required with --issuer=github: an empty subject list would accept every repository on github.com (see docs)`.
- `--subject` and `--audience` repeatable (or comma-separated).
- Output of the dry run equals the hand-written YAML (US8 test).

`kubectl describe wif NAME`: sections Spec (issuer, audiences, subjects, serviceAccount, mappings,
rules), Conditions (type, status, reason, message), Recent Subjects (subject, last seen), Events.

`kubectl auth whoami`: unchanged code; shows `authentication.k8s.io/federation` in Extra.
