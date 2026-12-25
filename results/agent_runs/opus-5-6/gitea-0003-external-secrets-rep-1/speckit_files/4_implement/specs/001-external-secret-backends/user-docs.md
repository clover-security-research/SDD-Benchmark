# External Secret Backends

> Draft for the companion PR in `gitea/docs` (Usage → Actions). A maintainer opens that PR.

Workflows can read secrets directly from HashiCorp Vault or AWS Secrets Manager when a job starts. Gitea does not store the values. Changing or revoking a secret in the backend applies to the next job that reads it.

## Before you start

An administrator enables the feature in `app.ini`:

```ini
[actions]
EXTERNAL_SECRETS = true
```

Organization owners then manage connections in **Settings → Actions → Secret Backends**, or through the API below `/orgs/{org}/actions/secret-backends`. Repositories owned by a user cannot use the feature.

**Know the limits.** Anyone who can run a workflow in a granted repository can use its grants. A job can misuse any value it has received, for example by sending it elsewhere. Limit sensitive paths to an [environment](#environments).

### Backends on a private address

Gitea only connects to a private or loopback address that is on the allow list. Use IP addresses or networks:

```ini
[security]
ALLOWED_HOST_LIST = 10.1.2.3/32
```

Only `https` endpoints are accepted. If a private authority signed the certificate, enter its certificate in the connection. Redirects are not followed, so use the cluster address of a Vault cluster.

### Time limit

A job fails if its secrets do not arrive within `EXTERNAL_SECRETS_TIMEOUT`, 4 seconds by default. This must stay below `fetch_timeout` in the runner's configuration, 5 seconds by default. For a slow backend, raise both:

```ini
[actions]
EXTERNAL_SECRETS_TIMEOUT = 15s
```

```yaml
# runner configuration
runner:
  fetch_timeout: 20s
```

## Using a secret

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - run: ./deploy.sh
        env:
          DB_PASSWORD: ${{ secrets.ext('vault-prod', 'secret/data/apps/shop', 'password') }}
```

The arguments are the connection, the path and the key.

- **Vault**: the path is the API path. For a KV version 2 engine it contains `data/`.
- **AWS**: the path is the name of the secret, not its ARN. The secret must be a JSON object.

The path may contain expressions with `github`, `inputs`, `vars`, `matrix`, `strategy` and `needs`, for example `'secret/data/${{ inputs.app }}/db'`. The connection and the key must be plain text.

References work in `env`, `steps`, `container`, `services`, `defaults` and `outputs`. If one of them is refused, the job fails before its first step, and its log gives the reason. The paths a run asked for are shown on the run page to users who can write to Actions.

### Reusable workflows

Use `secrets: inherit` if the called workflow contains references itself. Otherwise pass a reference under a name:

```yaml
jobs:
  deploy:
    uses: ./.gitea/workflows/deploy.yml
    secrets:
      DB_PASSWORD: ${{ secrets.ext('vault-prod', 'secret/data/apps/shop', 'password') }}
```

The grants of the repository in which the run takes place apply, not those of the repository with the workflow file.

### Which runs can use external secrets

Only runs caused by someone who can write code in the repository. These runs are always refused, also after a maintainer approves or re-runs them:

- every event on a pull request from a fork or created with `refs/for/`, including `pull_request_target`, comments, reviews and labels
- issues, comments and other events caused by someone without write access
- `workflow_run` and API calls from a job, if the run that caused them was refused
- runs created before the upgrade that added this feature

Scheduled runs are allowed.

## Setting up Vault

Gitea signs in to Vault with a short-lived token for each job, so no Vault credential is stored in Gitea.

1. Add a connection with your Vault address and the mount of its JWT auth method. Gitea then shows the **issuer**, **audience** and **subject** to use below.
2. Create a policy and enable the auth method:

   ```bash
   vault policy write gitea-shop - <<'POLICY'
   path "secret/data/apps/shop" { capabilities = ["read"] }
   POLICY
   vault auth enable jwt
   vault write auth/jwt/config \
     jwks_url=https://gitea.example.com/api/actions/oidc/jwks \
     bound_issuer=https://gitea.example.com/api/actions/oidc
   ```

3. Create a role. **It must check both the audience and the repository**, otherwise other jobs of your Gitea instance could sign in with it.

   ```bash
   vault write auth/jwt/role/gitea-shop - <<'ROLE'
   {
     "role_type": "jwt",
     "user_claim": "sub",
     "bound_audiences": ["<audience>"],
     "bound_claims": {"repository_id": "<repository ID>"},
     "claim_mappings": {"repository_id": "repository_id", "environment": "environment"},
     "token_policies": ["gitea-shop"],
     "token_type": "service",
     "token_ttl": "10m"
   }
   ROLE
   ```

   The repository ID is the `id` in `/api/v1/repos/{owner}/{repo}`. To check the subject instead, use `"bound_subject": "secret-backend:repo:<owner>@<owner ID>/<repo>@<repository ID>"`. The mapped claims appear in Vault's audit log.

4. Add a [grant](#grants) with the role `gitea-shop`.

If Vault cannot reach Gitea, use `jwt_validation_pubkeys` instead of `jwks_url`.

## Setting up AWS Secrets Manager

Every role needs a permission policy such as:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": "secretsmanager:GetSecretValue",
    "Resource": "arn:aws:secretsmanager:eu-west-1:123456789012:secret:apps/shop-*"
  }]
}
```

Add `kms:Decrypt` if the secret uses your own KMS key. The connection needs the endpoint of the region, `https://secretsmanager.eu-west-1.amazonaws.com`.

### Web identity

Recommended. No AWS credential is stored in Gitea, but AWS must be able to reach your Gitea instance over the internet.

1. Add a connection with the authentication **Web identity**.
2. In IAM, add an OpenID Connect provider with the issuer as its URL and the audience shown by Gitea.
3. Create a role with this trust policy. **It must check both `aud` and `sub`.**

   ```json
   {
     "Version": "2012-10-17",
     "Statement": [{
       "Effect": "Allow",
       "Principal": {"Federated": "arn:aws:iam::123456789012:oidc-provider/gitea.example.com/api/actions/oidc"},
       "Action": "sts:AssumeRoleWithWebIdentity",
       "Condition": {
         "StringEquals": {
           "gitea.example.com/api/actions/oidc:aud": "<audience>",
           "gitea.example.com/api/actions/oidc:sub": "secret-backend:repo:<owner>@<owner ID>/<repo>@<repository ID>"
         }
       }
     }]
   }
   ```

   For a grant limited to an environment, the subject ends with `:environment:<name>`.

### Access key

For instances AWS cannot reach. Gitea stores the key encrypted.

1. Create an IAM user that can only assume the roles of your grants, and an access key for it:

   ```json
   {
     "Version": "2012-10-17",
     "Statement": [{"Effect": "Allow", "Action": "sts:AssumeRole", "Resource": "arn:aws:iam::123456789012:role/gitea-*"}]
   }
   ```

2. Add a connection with the authentication **Access key**. Gitea then shows the external ID.
3. Create a role with this trust policy. **It must check both the external ID and the session name.**

   ```json
   {
     "Version": "2012-10-17",
     "Statement": [{
       "Effect": "Allow",
       "Principal": {"AWS": "arn:aws:iam::123456789012:user/gitea"},
       "Action": "sts:AssumeRole",
       "Condition": {
         "StringEquals": {
           "sts:ExternalId": "<external ID>",
           "sts:RoleSessionName": "gitea-<repository ID>"
         }
       }
     }]
   }
   ```

   For a grant limited to an environment, the session name is `gitea-<repository ID>-<environment>`.

Gitea never uses AWS credentials from its server's environment, files or instance role.

## Grants

A connection gives no access by itself. A grant lists:

- **Paths**: exact paths, or everything below one with a final `/*`
- **Role**: the Vault role, or the ARN of the AWS role
- **Repositories**: selected ones, or all. "All" includes repositories created later
- **Environment**: optional

Give each repository its own role where you can, so that the backend enforces the same limit. If several grants cover a path, the most specific one is used.

Removing a grant or disabling the connection applies to all jobs that have not started, including waiting ones.

## Environments

An environment limits a grant to certain branches and tags. Add `production` with the branch `main` to the connection, choose it in the grant, and declare it in the job:

```yaml
jobs:
  deploy:
    environment: production
```

Patterns such as `release/*` are allowed. **Require the branch or tag to be protected** also needs a matching protection rule. Pull request runs never qualify. Without this limit, anyone who can push a branch can read the granted paths from it.

## Dynamic credentials

Vault can create a credential for each job, for example with its database engine. Reference it like any other secret. Gitea renews the credential while the job runs and revokes it when the job ends, usually at once and otherwise within a minute, if Vault is reachable.

The Vault role needs `"token_type": "service"`. Both the token and the credential must last at least 3 minutes, and the job can run no longer than their maximum TTL.

## Passing a Vault token to a tool

Tools such as Terraform can talk to Vault themselves. Turn on **Allow jobs to request a backend token** in the connection, then:

```yaml
env:
  VAULT_TOKEN: ${{ secrets.ext_token('vault-prod') }}
```

- The token can only read the job's granted paths, and is revoked when the job ends.
- Gitea refuses the token if the role's policies allow anything beyond those paths. Rules with `+` always count as beyond.
- The policy must also allow the token to be created: `path "auth/token/create" { capabilities = ["update"] }`.
- All of the repository's grants on the connection must use the same role.
- The token lasts 15 minutes. A longer job must renew it, for example with `vault token renew`.
- Not available for AWS.

## Operating

- Enabled connections are checked every 5 minutes. **Check Now** checks one immediately.
- In an incident, disable the connection. New jobs that need it fail, and credentials in use are revoked.
- With the audit log enabled, it records changes to connections, grants and environments, every allowed or refused secret, and every renewal and release. It contains paths, never values.
- With metrics enabled, `gitea_secret_backends`, `gitea_secret_backend_resolutions` and `gitea_secret_backend_leases` are available. A `release_failing` lease is retried until it expires.

### Common errors

| Message | What to do |
|---|---|
| no grant covers this repository and path | Compare the path with the grant. Vault KV version 2 paths need `data/` |
| this run was caused by someone who can't write to the repository | See [which runs can use external secrets](#which-runs-can-use-external-secrets) |
| the grant is limited to an environment this job may not use | Declare the environment, and check its branches and tags |
| the backend refused access | Check the role's audience, repository and policy in the backend |
| the secret or its key does not exist | Check the path and key. AWS secrets must be JSON objects |
| the backend can't be reached | Check the endpoint, its certificate and `ALLOWED_HOST_LIST` |
| the backend did not answer in time | Raise `EXTERNAL_SECRETS_TIMEOUT` and the runner's `fetch_timeout` |
| tokens are not available for this job | Check the switch in the connection, and that the policy allows only granted paths |
