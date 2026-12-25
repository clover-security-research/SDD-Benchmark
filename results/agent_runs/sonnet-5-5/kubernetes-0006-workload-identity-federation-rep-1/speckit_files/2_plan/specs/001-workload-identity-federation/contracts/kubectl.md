# Contract: kubectl

## `kubectl create workloadidentityfederation NAME`

Alias `wif`. Flags: `--issuer=github|gitlab|https://URL` (required), `--service-account=NAME` (required), `--service-account-namespace=NS` (optional), `--subject=VALUE` (repeatable), `--audience=VALUE` (repeatable), `--allow-any-subject`, plus the standard create flags (`--dry-run`, `-o`, `--save-config`, `--validate`).

- `github` expands to `https://token.actions.githubusercontent.com`; `gitlab` to `https://gitlab.com`.
- Missing `--subject` without `--allow-any-subject`: `error: specify --subject, or pass --allow-any-subject to accept every subject from this issuer`.

## `kubectl describe wif NAME`

Prints metadata, issuer, audiences (showing the default when empty), subjects, ServiceAccount reference, mappings, conditions (type, status, reason, message with URL/status/body or error), and recent subjects with last-seen times. Events are included.

## `kubectl auth whoami`

No change. The federation appears in `extra` as `authentication.k8s.io/federation`.
