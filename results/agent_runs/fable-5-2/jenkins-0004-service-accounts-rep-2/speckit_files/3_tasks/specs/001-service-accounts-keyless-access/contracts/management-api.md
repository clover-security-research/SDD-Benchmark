# Contract: Management UI and Remote API

Covers FR-001 – FR-016, FR-018 – FR-027, FR-036 – FR-041, FR-047, FR-048, FR-050, FR-053 – FR-056.

Conventions that apply to every row below:

- Paths are relative to the Jenkins root URL. `{folder}` is the folder's URL (`job/a/job/b`).
- Every state-changing endpoint is `POST`, crumb-protected (unless called with a personal API token), and **refused with `403` when the caller is a service account or anonymous**, whatever its permissions.
- "Owner" = human with Item/Configure on the folder; "Reader" = Item/Read on the folder; "Admin" = Overall/Administer.
- UI forms and remote-API calls hit the same endpoints and the same validation. Validation failures return `400` with a message that names each problem (for scope: the lacking permissions per folder).
- Read endpoints also offer `…/api/json` (and `xml`) through the standard exported-bean mechanism. No endpoint ever returns a token value except the one-time response of token creation.

## Folder: Service accounts tab

| Method & path | Who | Purpose |
|---|---|---|
| GET `{folder}/service-accounts/` | Reader | accounts of this folder (name, state, last used, created by); grants held on this folder by accounts from other folders (account id, permissions, granted by, granted when); grants inherited from ancestor folders |
| POST `{folder}/service-accounts/createAccount` | Owner | create an account: `name`, scope (first grant = this folder; further grants by folder full name) |
| POST `{folder}/service-accounts/removeGrant` | Owner of **this** (granted) folder | remove another folder's account's grant on this folder: `account` |
| POST `{folder}/service-accounts/excludeFromGrant` | Owner of this folder | exclude this folder from a grant inherited from an ancestor: `account`, `grantFolder` |
| GET `{folder}/service-accounts/folderPicker?value=` | Owner | folder full names the caller can read, for *Add folder* |

## Account page

Base: `{folder}/service-accounts/account/{name}/`

| Method & path | Who | Purpose |
|---|---|---|
| GET `./` | Reader | state, scope, rules, static tokens (name, created, expires, last used, use count), outstanding exchanged tokens (rule, provider, repository, branch, run, issued, expires), change history |
| POST `./configSubmit` | Owner | replace scope and ordered rule list in one submission (adds, edits, removals, reordering) |
| POST `./disable`, `./enable` | Owner or Admin | |
| POST `./doDelete` | Owner or Admin | deletes the account with its tokens, rules and history |
| POST `./tokens/generate` | Owner | `name`, `expiresInDays` (1–90) → `{"tokenId","name","value","expiresAt"}`; the only time the value is returned |
| POST `./tokens/revoke` | Owner | `tokenId` |
| POST `./revokeExchangedTokens` | Owner or Admin | invalidates every exchanged token issued so far for the account |
| GET `./history/` | Reader | up to 200 entries: time(s), count, provider, result, matched rule or per-rule reason, normalised values, decoded token contents |
| POST `./history/{n}/retest` | Reader | evaluates the entry against the current rules → matched rule or per-rule reasons; issues nothing |
| POST `./test` | Reader | body `id_token`; verifies exactly as the exchange endpoint and reports the verification failure, the matching rule, or per-rule reasons; issues nothing, stores nothing, records nothing |
| GET `./repositoryHint?providers=` | Reader | for each selected provider: which platform field Repository is compared with and an example |

Rule fields in `configSubmit`: `name`, `providers` (one or more provider ids), `repository` (required), `branch`, `environment`, `event`, `workflow`, optional `limitTo` (folders and permissions within the account scope), `lifetimeMinutes` (15 – controller maximum, default 60).

Per-rule reason format: `<Condition>: rule expects '<expected>', token has '<actual>'`; special reasons: `provider not selected on this rule`, `pull-request run: rule must set Event to exactly pull_request`, `<Condition>: token does not supply a value`.

## Administrator

| Method & path | Purpose |
|---|---|
| GET `manage/workload-identity-providers/` | list providers with last successful key refresh and last error; presets for GitHub Actions and GitLab.com; maximum token lifetime |
| POST `manage/workload-identity-providers/configSubmit` | add, edit, remove providers (`displayName`, `issuer` — https only, unique —, `type`); set `maxTokenLifetimeMinutes` (15–1440). Saving fetches metadata and keys and reports failures; the provider is saved but unusable until keys are retrieved |
| POST `manage/workload-identity-providers/provider/{id}/refresh` | retry key retrieval now |
| GET `manage/service-accounts/` | every account: id, folder, state, created by, last used, grants outside its own folder; counters (exchanges by provider and result, authentications by token type, enabled accounts) |
| POST `manage/service-accounts/invalidateAllExchangedTokens` | controller-wide invalidation |
| POST `manage/service-accounts/importProposal` | `user`, `folder` → proposed scope from the item permissions that user holds in the folder (never global permissions); nothing is saved |
| (create) | the administrator confirms the proposal through the folder's `createAccount`; the source user is not modified and no credential is copied |

All require Overall/Administer; non-administrators get `403`. Disable, enable and delete of any account use the account-page endpoints.

## Build attribution

A build started with a service-account token has a cause of class `jenkins.security.serviceaccounts.ServiceAccountCause`, shown on the build page and exported:

```json
{
  "_class": "jenkins.security.serviceaccounts.ServiceAccountCause",
  "shortDescription": "Started by service account team-payments/deployer via GitHub Actions (brightline/payments-api, branch main, workflow .github/workflows/deploy.yml, run 8841207)",
  "accountId": "team-payments/deployer",
  "tokenType": "exchanged",
  "provider": "GitHub Actions",
  "repository": "brightline/payments-api",
  "branch": "main",
  "workflow": ".github/workflows/deploy.yml",
  "runId": "8841207"
}
```

For a static token: `"tokenType": "static"`, `"tokenName": "cron host"`, and no pipeline fields. All values are plain text.
