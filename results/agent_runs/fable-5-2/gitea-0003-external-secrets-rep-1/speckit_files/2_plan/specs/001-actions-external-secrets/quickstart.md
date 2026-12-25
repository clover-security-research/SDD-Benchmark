# Quickstart: Validating External Secret Backends

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

How to prove the feature works. Details of requests and syntax are in [contracts/](contracts/); tables and outcomes are in [data-model.md](data-model.md).

## Prerequisites

- A build of this branch: `make build`
- For the manual run only: Docker, for a local Vault in dev mode, and a registered Gitea runner

## Automated checks

No external service is needed; backends are faked with local HTTP servers.

```bash
# path rules, reference parsing, providers, resolution
go test ./models/secret/ ./modules/secretbackend/... ./modules/actions/jobparser/ ./services/secrets/ ./services/actions/

# end to end through the runner protocol, and the API with its permissions
make test-integration#TestActionsExternalSecrets
make test-integration#TestAPIActionsSecretBackends

# the new tables
make test-migration
```

Expected: all pass. The integration tests cover, by user story:

| Story | Proven by |
|---|---|
| US1 | create, list, edit and delete as owner; refusal for a member; credential absent from every response; address change without credential refused; forbidden address refused; 404 with the feature off |
| US2 | a job receives the fake backend's value in its secrets; a path built from an input is checked after filling in; `..`, empty and encoded segments fail with no backend request; ungranted, foreign and missing connections give one identical message; the job summary lists references and no value |
| US3 | a fork pull request run fails with no backend request and a denial event; a fork has no grant; a called workflow resolves only with `secrets: inherit` |
| US4 | two consecutive jobs see a value changed in between; a deleted value fails the second job; a leased read stores a lease that is revoked when the job ends, and when its grant is removed |
| US5 | the fake Vault receives a login whose token names the job's repository; the fake STS receives the repository tags; a backend 403 fails the job although the grant covers the path; a role without a repository-specific identity is refused on save |
| US6 | enabling passthrough is refused for both types |
| US7 | events exist for resolved and denied references; audit entries exist for connection and grant changes |

## Manual run against Vault

1. Start Gitea with the feature on and the local Vault allowed:

   ```ini
   [actions]
   EXTERNAL_SECRETS_ENABLED = true

   [security]
   ALLOWED_HOST_LIST = loopback
   ```

2. Start Vault and configure it as [contracts/backend-requirements.md](contracts/backend-requirements.md) describes: a JWT mount trusting `<gitea-url>/api/actions/oidc`, a role bound to the organization, an AppRole for Gitea, and a KV secret at `secret/data/apps/shop/db` with key `password`.

   ```bash
   docker run --rm -p 8200:8200 -e VAULT_DEV_ROOT_TOKEN_ID=root hashicorp/vault
   ```

3. In **Org → Settings → Actions → Secret backends**, add a `vault` connection named `prod-vault` at `http://127.0.0.1:8200`. Expected: it is listed as reachable and the credential field shows only that one is set.
4. Add a grant: selected repository `shop`, path `secret/data/apps/shop`.
5. In `shop`, push the workflow from [contracts/workflow-syntax.md](contracts/workflow-syntax.md), reduced to the Vault reference, with a step that echoes the secret.

Expected outcomes:

| Action | Result |
|---|---|
| run the workflow | job succeeds; the echoed value is `***`; the job summary lists `DB_PASSWORD`, `prod-vault`, the path and `password` |
| change the value in Vault, re-run | the job uses the new value |
| delete the secret in Vault, re-run | job fails before any step: not found |
| change `path` to `secret/data/apps/other/db` | job fails before any step: outside the granted paths; Vault's audit log shows no read |
| run the same workflow in a second, ungranted repository | job fails: connection not available to this repository |
| open a pull request from a fork that edits the workflow | job fails: not available to runs from fork pull requests |
| remove the grant, re-run | job fails: connection not available to this repository |
| read Vault's audit log | each read is attributed to the repository's entity alias |
| open **Secret backends → Events** | one row per attempt above with its outcome |
| set `EXTERNAL_SECRETS_ENABLED = false`, restart | the settings page is gone; the job fails: feature disabled; a job using only stored secrets still passes |

6. Search for the secret value and the AppRole `secret_id` in the database dump and the Gitea log. Expected: no occurrence (SC-010).

## Manual run against AWS

Same steps with an `aws-secrets-manager` connection set up per [contracts/backend-requirements.md](contracts/backend-requirements.md) and a secret named `apps/shop/api-key`. Expected in addition: CloudTrail shows `GetSecretValue` by `assumed-role/<role>/gitea-repo-<id>-run-<id>`, and a role policy conditioned on `aws:PrincipalTag/gitea-repository-id` denies a second granted repository.
