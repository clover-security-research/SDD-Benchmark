# Contract: Backends

## Identity statement

A JWT (RS256) from the existing issuer `<ROOT_URL>api/actions/oidc`, valid for 5 minutes and used once.

| Claim | Value |
|---|---|
| `aud` | `gitea-secret-backend:<connection uid>` |
| `sub` | `secret-backend:repo:<owner>@<owner id>/<repo>@<repo id>`, plus `:environment:<name>` for an environment-limited grant |
| `repository_id`, `repository_owner_id` | Stable IDs. They do not change on rename |
| `environment` | Environment name, or an empty string |
| Others | `repository`, `repository_owner`, `ref`, `ref_type`, `ref_protected`, `run_id`, `run_attempt`, `event_name`, `job_id` |

The backend **must** check `aud`, and must check the repository through `sub` or `repository_id`. Jobs cannot obtain a token with this audience ([research R4](../research.md#r4-keeping-jobs-from-imitating-giteas-identity)). `environment` is set only when Gitea has verified it.

## Go interface (`modules/secretbackend`)

```go
type Backend interface {
	Check(ctx context.Context) error
	Login(ctx context.Context, id Identity) (Session, error)
}

type Session interface {
	Read(ctx context.Context, path string) (*Secret, error) // Secret: Fields, and Lease when dynamic
	Close(ctx context.Context) error                        // releases the session and everything it leased
}

// implemented by Vault sessions only
type LeasedSession interface {
	Session
	Handle() ([]byte, error) // to be encrypted by the caller
	Renew(ctx context.Context) (expires time.Time, err error)
	PassthroughToken(ctx context.Context, allowedPaths []string) (string, error)
}
```

`Identity` holds the role, the session name and a function that signs a statement. All errors are one of the reasons in [data-model.md](../data-model.md#reasons), and contain no response body.

## HashiCorp Vault

All requests go to `<endpoint>/v1/`, with `X-Vault-Token` and, if set, `X-Vault-Namespace`.

| Purpose | Request |
|---|---|
| Sign in | `POST auth/<mount>/login` with `role` and `jwt` |
| Read | `GET <path>` |
| Renew | `POST auth/token/renew-self`, `POST sys/leases/renew` |
| Release | `POST auth/token/revoke-self` |
| Passthrough | `POST auth/token/create` with `ttl: 15m`, then as the child `GET sys/internal/ui/resultant-acl` |
| Health | `GET sys/health?standbyok=true&perfstandbyok=true` |

- A KV version 2 response is recognized by `data.data` next to `data.metadata.version`, and its inner `data` is used.
- A response with a non-empty `lease_id` is a dynamic credential. It is refused unless the session is a renewable service token and both the session and the lease last at least 3 minutes.
- **Passthrough check**: refuse if the token is root, has `sudo` anywhere, or has a rule outside the granted paths. Rules with `+` are outside. Within granted paths only `read` is accepted, and `deny` is always accepted. The paths in Vault's own `default` policy and `auth/token/create` are ignored. A response in an unexpected form is a refusal.

Role requirements: `role_type: jwt`, `bound_audiences`, `bound_claims.repository_id`, and `token_type: service` for dynamic credentials or passthrough.

## AWS Secrets Manager

SigV4-signed POST requests. The credential comes only from the connection.

| Purpose | Request |
|---|---|
| Sign in (`web_identity`) | STS `AssumeRoleWithWebIdentity`, unsigned, with the statement |
| Sign in (`access_key`) | STS `AssumeRole`, with the connection's UID as external ID |
| Read | Secrets Manager `GetSecretValue`, current version |
| Release | None. Credentials are kept in memory only and dropped after the read |
| Health | Any HTTP response from both endpoints. For `access_key`, also STS `GetCallerIdentity` |

- `DurationSeconds` is 900, the minimum AWS allows. The session name is `gitea-<repo id>[-<environment>]`, which appears in CloudTrail.
- The role's trust policy must limit `sub` (`web_identity`), or `sts:RoleSessionName` and `sts:ExternalId` (`access_key`).
- `SecretBinary` is not supported and returns `not_found`.
- Leases and passthrough are not available.
