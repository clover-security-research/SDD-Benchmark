# Documentation Draft: External Secret Backends

Text for the companion pull request in <https://gitea.com/gitea/docs> (task T083). It has not been submitted. The setup commands are not repeated here: copy the chapters from [backend-identity.md](contracts/backend-identity.md) and [workflow-syntax.md](contracts/workflow-syntax.md) where marked.

## Configuration cheat sheet

`[actions]`

- `EXTERNAL_SECRETS`: **false**: Let organizations connect external secret backends (HashiCorp Vault, AWS Secrets Manager) for use in workflows. Backends on private or loopback addresses must be allowed by `[security]` `ALLOWED_HOST_LIST`.

`[cron.check_secret_backends]`

- `ENABLED`: **true**: Check that external secret backends are reachable. Does nothing while `[actions]` `EXTERNAL_SECRETS` is false.
- `RUN_AT_START`: **true**
- `NOTICE_ON_SUCCESS`: **false**
- `SCHEDULE`: **@every 5m**

## User guide

### External secrets

Workflows can read secrets directly from HashiCorp Vault (or OpenBao) and AWS Secrets Manager. Gitea reads them when a job starts, gives them only to that job, and never stores them.

### Before you start

As the instance administrator:

1. Set `EXTERNAL_SECRETS = true` in `[actions]` and restart Gitea.
2. If the backend has a private address, add it to `ALLOWED_HOST_LIST` in `[security]`.
3. If Gitea uses an outbound proxy, restrict the targets in the proxy. Gitea can then check only the address of the proxy.
4. Set `RECORD_OUTPUT = database` in `[audit]` to record who changes connections and grants. `RETENTION_DAYS` in the same section also limits how long the usage of secrets is kept.

The backend must be able to reach Gitea at its `ROOT_URL` to verify identity tokens. This is not needed for AppRole and AWS access keys.

### Prepare the backend

Every job logs in with its own identity, so the backend can decide and record which repository reads a secret. Allow each repository to read only what it needs, and bind the rules to repository IDs. Names can be reused after a rename.

> Insert "Vault with JWT", "Vault with AppRole", "AWS" and "Permission check" from `backend-identity.md`.

AWS limits names and tags. An environment name that is used with AWS may contain only letters, digits, spaces and `_ . : / = + - @`.

### Connect the backend

Organization owners find **Secret backends** in the organization settings under **Actions**. Add a connection, then use **Test connection** with one of your repositories. The test checks the identity of its jobs but reads no secret.

### Grant access

A connection alone gives no access. Add a grant with the repositories and the paths they may read. `*` matches one path segment, and `**` at the end matches everything below.

**Everyone who can push to a repository can use its grants**, because they can change its workflows. To protect production secrets, add an environment to the grant and list protected branches or tags. The grant then works only for jobs that declare this environment and run from such a branch or tag.

"All repositories" includes repositories that are created later.

### Use a secret

> Insert "Secret reference", "Backend token (passthrough)" and "Limits" from `workflow-syntax.md`.

Values are masked in the job log. Do not write them to artifacts or job outputs.

### Pull requests from forks

External secrets are never available to runs that were triggered from a fork or by someone without write access. This includes `pull_request_target`, comments, and runs that a maintainer approves or runs again. Stored secrets behave as before.

### Rotation

A job always gets the value that is current when it starts, and running it again reads the value again. A job that is already running keeps the value it got. If you revoke a secret in the backend, a running job can fail.

Credentials with a lease, such as database logins, are renewed while the job runs and released when it ends. If the backend does not allow a lease to last as long as the job, a warning is added to the job log.

If the backend is unavailable, Gitea tries again for about 30 seconds and then fails the job. An older value is never used.

### Find problems

> Insert the table "Failure messages" from `workflow-syntax.md`.

- **Secret usage** in the settings of the connections lists every use, refusal and failure, without values.
- The backend's own audit log shows the repository and run of every read.
- The page of a job lists its external secrets for users with write access.
