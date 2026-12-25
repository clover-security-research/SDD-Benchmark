# Git sync interfaces

## Outline RPC

POST JSON under `/api/gitSync.<action>` using Koa auth, validation, CSRF, rate limits, standard data envelopes and Outline errors. Resolve collection slugs once and use canonical UUIDs. Require current collection update ability for management. Disabled workspaces reject tests and setup before network access. Allow local unlink while paused.

| Action | Request | Result |
|---|---|---|
| test | collectionId, provider (github/gitlab/gitea/other), cloneUrl, optional token, branch, folder (docs/), direction (twoWay/fromGit) | ok, read and write probe state, verified head or safe failure. No persistence or ref mutation. |
| create / update | Same settings and disclosure acknowledgement, expected generation on update | Revalidate, reject duplicate link or stale generation, return manager view and queued run ID. Omitted credentials retained only for unchanged repository. Reject competing embedded and separate tokens. |
| info | collectionId | Reader status with manager setup fields only for authorized managers. |
| takeover / retry / unlink | collectionId, expected generation | Updated owner, queued reconciliation or removal confirmation respectively. |
| imports | collectionId optional, cursor, limit | Paginated authorized initial runs for Settings → Import. |

Use existing team update RPC for admin-only Features preference. Enforce field authorization server-side. Return validation, authorization, stale state and rate errors through standard middleware. Distinguish rejected credentials, missing repository/ref, proxy status, TLS, timeout and unreachable service where observable. Never infer hidden repository existence from ambiguous provider errors.

## Reader contract

Collection header “Synced with Git” opens a keyboard-accessible panel. Include pending, current, paused or failed state, clean repository URL, branch, Open in Git, last success SHA/time (nullable), owner display name, webhook URL, recent run summaries and safe last failure. Use a dedicated projection through existing collection share resolution for public visitors. Validate live share scope, exclude document-only shares, private paths, emails, management fields and secrets. Show conflict notice only on authorized documents. Mapped read-only pages explain why and link to Git.

Collection → Settings → Git adds provider selector, credentials, selection, test feedback, disclosure, progress, management actions and named-provider secret. Show affected relative paths only to managers. Use allowlisted method, operation, clean host, status and recognized safe response fragments with a length cap across UI, logs, tracing and audit. Replace unrecognized bodies with a neutral explanation. Disable request body logging for credential routes.

## Webhook and transport

POST `/api/gitSync.hook/:hookId` accepts bounded raw JSON before body parsing. Rate limit by link and sender. Return 404 for obsolete IDs, 403 for mixed, incomplete or invalid provider proofs, 400 for malformed input, 204 for ignored events and 202 for accepted durable prompts.

| Provider | Push marker | Proof |
|---|---|---|
| GitHub | X-GitHub-Event push | X-Hub-Signature-256, sha256= plus HMAC-SHA256 hex over raw bytes |
| GitLab | X-Gitlab-Event Push Hook | X-Gitlab-Token |
| Gitea | X-Gitea-Event push | X-Gitea-Signature, HMAC-SHA256 hex over raw bytes |

Compare proofs in constant time. Other uses Gitea-compatible transport and generic notifications. Only absence of all provider markers permits unsigned prompts on any link. Ignore generic body instructions and fetch configured head independently. For verified pushes check repository and exact refs/heads branch, union commits’ added/modified/removed lists and verify against tree diff including truncated lists. Never trust supplied URLs. Branch deletion is a failure.

Allow only canonical HTTPS repository operations, including private DNS hosts. Reject query, fragment, control characters, local machine, link-local and metadata destinations. Validate resolved addresses and bind connections to approved results. Disable redirects, interactive prompts, hooks, inherited credentials and other protocols. Supply secrets through scoped askpass with private IPC, never arguments. Limit Git service discovery and upload/receive operations to the selected path. Use separate public-only image fetches with redirect and DNS revalidation. Bound response consumption and avoid exposing raw subprocess output.
