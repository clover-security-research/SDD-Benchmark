# Contract: kubectl, kube-apiserver Flags and Consent Annotation

## kubectl

### `kubectl create workloadidentityfederation`

Alias: `kubectl create wif` (short name resolution through the API's `wif` short name).

| Flag | Required | Repeatable | Meaning |
|---|---|---|---|
| `--issuer` | yes | no | Issuer URL. `github` expands to `https://token.actions.githubusercontent.com`; `gitlab` expands to `https://gitlab.com` (FR-036). Any other value is used verbatim and must be `https`. |
| `--serviceaccount` | yes | no | `<name>` for the same namespace, or `<namespace>/<name>` for a cross-namespace reference. |
| `--subject` | no | yes | Exact subject or `prefix*`. Passed through verbatim (spec Assumptions: no subject builder in alpha). |
| `--audience` | no | yes | Audience. Default is the API server's default when omitted. |
| `--discovery-url` | no | no | Optional discovery URL. |
| `--ca-file` | no | no | Optional PEM file for `issuer.certificateAuthority`. |

Errors name the flag and the accepted form, for example: `--issuer: must be an https URL, or one of github, gitlab`.

Exit codes follow other `kubectl create` commands: `0` on success, `1` on validation failure.

### `kubectl describe workloadidentityfederation <name>`

Prints, in order: spec, `IssuerReady` and `ServiceAccountFound` conditions with reason and message, and `Recent Subjects` with last-seen time. Shows the cause of every issuer failure type in FR-031 without API server logs (SC-006).

### `kubectl get workloadidentityfederation`

Columns: `NAME`, `ISSUER`, `SERVICEACCOUNT`, `ISSUER-READY`, `AGE`.

## kube-apiserver flags

All flags apply only when the `WorkloadIdentityFederation` gate is enabled.

| Flag | Default | Meaning | Requirement |
|---|---|---|---|
| `--workload-identity-federation-max-per-namespace` | `50` | Maximum federations per namespace. Best-effort under concurrency (R11). | FR-040 |
| `--workload-identity-federation-identity-cache-ttl` | `15m` | Lifetime of the mapping cache (R6). | FR-040, FR-037 |
| `--workload-identity-federation-serviceaccount-grace-period` | `24h` | Grace window after the referenced ServiceAccount is deleted. `0` makes deletion take effect immediately. | FR-022, FR-040 |

Invalid values fail startup with the flag name and the accepted range, for example: `--workload-identity-federation-max-per-namespace: must be at least 1`.

## Consent annotation

On a ServiceAccount in namespace `<target>`:

| Field | Value |
|---|---|
| Key | `authentication.kubernetes.io/workload-identity-federation-namespaces` |
| Value | Comma-separated namespace names, for example `ci-system,ci-system-eu`. Whitespace around entries is trimmed. Each entry must be a DNS label. `*` is not accepted. |
| Who sets it | The owner of `<target>` (FR-021). Creating a federation grants nothing. |
| Effect | A federation in a listed namespace may reference this ServiceAccount. Removing the namespace from the list refuses the federation's tokens and sets `ServiceAccountFound` to `False` with reason `NotConsented` (User Story 3). |

Invalid values are rejected by the admission path that handles ServiceAccount updates, not silently ignored. The error names the annotation key and the offending entry.

## Compatibility

- Clients that never set the new annotation or create federations see no change (FR-044).
- A federation written with the gate on remains stored, unused, when the gate is off. Re-enabling restores it (Downgrade edge case).
