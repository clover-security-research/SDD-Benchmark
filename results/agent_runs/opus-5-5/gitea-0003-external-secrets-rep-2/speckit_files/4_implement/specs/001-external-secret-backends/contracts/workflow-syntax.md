# Contract: Workflow syntax and job behaviour

This contract covers the `jobs.<job_id>.external-secrets` key and the user-visible outcome of resolution. The design rationale is in [research.md](../research.md) R1, R2, R6, R10, R11, and R13.

## Grammar

```yaml
jobs:
  <job_id>:
    environment: <name> | { name: <name>, url: <url> }   # now retained, used for grants and the `environment` claim
    external-secrets:
      <SECRET_NAME>:                 # stored-secret naming rules; must not collide with any secret visible to the job
        connection: <connection>     # literal, an org-level connection of the run repository's owner
        path: <path>                 # may contain ${{ github.* | inputs.* | vars.* | matrix.* | needs.* }}
        key: <key>                   # literal
        version: <version>           # optional; Vault: positive integer, AWS: VersionId; omit to follow the latest
      <TOKEN_NAME>:
        connection: <connection>
        passthrough: true            # Vault connections with passthrough enabled only
```

- The key is allowed only on jobs that have `steps:`. A job that calls a reusable workflow (`uses:`) cannot declare it.
- Jobs inside a called workflow may declare it. They resolve only if every caller passes `secrets: inherit`.
- Values are exposed only through `${{ secrets.<SECRET_NAME> }}`, and the runner masks them like stored secrets.

## Resolution order at job start

The first failure stops resolution and fails the job. No step runs.

1. `[actions] EXTERNAL_SECRETS` is off. The job fails with *disabled*.
2. The run repository is user-owned. The job fails with *not permitted* (`user_owned_repository`).
3. The run is a fork pull request (not `pull_request_target`). The job fails with *not permitted* (`fork_pull_request`). No backend call is made.
4. The job is in a called workflow without `secrets: inherit` all the way up the caller chain. The job fails with *not permitted*.
5. Each reference is evaluated, then:
   - Its name and collision rules are checked. A failure is *invalid*.
   - Its path is expanded and normalized. A failure is *invalid*.
   - The connection is looked up in the run repository's org. A missing connection is *invalid* (`unknown_connection`). A disabled connection is *not permitted*.
   - The grants are matched. A failure is *not permitted*, with the specific reason.
6. Only when every reference passed steps 1–5:
   - Gitea logs in once per connection with the job identity.
   - It reads the values concurrently, within `EXTERNAL_SECRETS_TIMEOUT`.
   - For passthrough, it checks the token's `explicit_max_ttl`.
   - Backend refusals are *refused by backend*. Timeouts, network errors, and 5xx responses are *backend unavailable*.

Every reference produces one resolution event with its outcome.

## Job summary (FR-024, FR-014)

On success, the job summary gets a section like this:

```markdown
### External secrets
| Name | Connection | Path | Key | Version |
|---|---|---|---|---|
| DB_PASSWORD | vault-prod | secret/data/payments/db | password | 7 |
| VAULT_TOKEN | vault-prod | (passthrough) | | |
```

On failure, the section looks like this:

```markdown
### External secrets
Could not resolve `DB_PASSWORD` from `vault-prod`: not permitted by the organization's usage policy (path `secret/data/billing/db` is not granted to this repository).
```

Neither message ever contains backend response bodies, values, or tokens.

## Error categories (exact user-facing wording, in `locale_en-US.json`)

| Category | Message prefix |
|---|---|
| disabled | External secrets are disabled on this instance. |
| not permitted | Not permitted by the organization's usage policy: … |
| refused by backend | Access denied by backend. |
| unavailable | Backend unavailable. |
| invalid | Invalid external secret reference: … |
