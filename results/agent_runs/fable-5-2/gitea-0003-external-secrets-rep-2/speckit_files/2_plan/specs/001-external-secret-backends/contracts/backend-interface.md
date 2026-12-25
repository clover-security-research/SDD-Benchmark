# Contract: Backend Interface

The internal boundary between Gitea's resolution logic and a secret backend, in `modules/secretbackend`. Vault and AWS Secrets Manager implement it in 1.29; the 1.30 backends are added behind it. Signatures here fix responsibilities, not final Go code.

## Responsibilities

The **service** (`services/secretbackend`) decides whether a reference may be read: feature flag, connection lookup, called-workflow rule, path validation, grants, fork pull requests. It writes the records and owns lease rows.

A **backend** only talks to its secret manager. It never sees a reference that the service has not authorized, and it never touches the database.

## Interface

```go
// Backend is one connection's client. It is built per use from the connection's
// decrypted settings and an HTTP client that enforces the outbound policy.
type Backend interface {
    // Check verifies that the stored credential works. It returns no backend content.
    Check(ctx context.Context) error

    // Open authenticates as the job, so that the backend can attribute and
    // authorize the reads that follow.
    Open(ctx context.Context, identity JobIdentity) (Session, error)

    // Renew extends a lease issued earlier, using the stored credential.
    Renew(ctx context.Context, lease LeaseRef) (expires time.Time, err error)

    // Revoke ends a lease issued earlier. Revoking one that is already gone succeeds.
    Revoke(ctx context.Context, lease LeaseRef) error
}

type Session interface {
    // Read returns the value of one key. It may report a lease.
    Read(ctx context.Context, path, key, version string) (Value, error)

    // Passthrough returns a credential for the job, after verifying that it can
    // read nothing outside allowedPrefixes. ErrUnsupported if the backend cannot.
    Passthrough(ctx context.Context, allowedPrefixes []string) (Value, error)

    // Close ends the session. If leases were reported, it returns what must be
    // stored to renew and revoke them later; otherwise the session's access is
    // revoked immediately.
    Close(ctx context.Context) (*LeaseRef, error)
}
```

| Type | Content |
|------|---------|
| `JobIdentity` | Signed job identity token (for Vault), repository ID and name, owner ID, environment, run ID, job ID, and the paths the job will read (for the AWS session policy) |
| `Value` | The secret string, whether it is leased, and its expiry |
| `LeaseRef` | Token accessor, lease IDs, expiry. Contains no credential |

## Rules for implementations

- Use only the HTTP client handed in. Do not build clients, read environment variables, use ambient cloud credentials or instance metadata (FR-006, FR-009).
- Do not follow redirects.
- Return errors of the package's error type with one of the categories below and, at most, the HTTP status. Never include response bodies, headers or request URLs with query strings (FR-011).
- Do not log values, tokens or response bodies at any log level.
- Honor the context deadline; the service sets the overall bound.
- Keep no state between calls other than what `Close` returns.

## Error categories

| Category | Meaning | Typical cause |
|----------|---------|---------------|
| `denied` | The backend refused the acting identity | Vault 403, AWS `AccessDenied` |
| `not_found` | Path does not exist or the version is gone | Vault 404, AWS `ResourceNotFoundException` |
| `key_not_found` | Path exists but has no such key | |
| `unreachable` | Connection failed, TLS failed, or the outbound policy refused the address | |
| `timeout` | Deadline exceeded | |
| `unauthorized` | The stored credential was rejected (health check and lease handling only) | |
| `error` | Anything else, including redirects and malformed responses | |

The service maps these to the reasons in [data-model.md](../data-model.md).

## Capabilities by backend in 1.29

| Capability | Vault | AWS Secrets Manager |
|------------|-------|---------------------|
| Reads attributed to the repository | JWT login as the job | `AssumeRole` with session tags |
| Version pinning | KV v2 version | Version ID |
| Leased credentials | Yes | No |
| Passthrough | Yes, after scope verification | No (`ErrUnsupported`) |
| Health check | AppRole login | `GetCallerIdentity` |

## Backend calls used

**Vault** (all under `{address}/v1/`, with `X-Vault-Namespace` when set):

| Purpose | Call | Authenticated with |
|---------|------|--------------------|
| Open | `POST auth/{mount}/login` | Job identity token |
| Read | `GET {path}` (`?version=` when pinned) | Job's Vault token |
| Passthrough scope check | `GET sys/internal/ui/resultant-acl` | Passthrough token |
| Close without leases | `POST auth/token/revoke-self` | Job's Vault token |
| Check | `POST auth/approle/login` | Stored AppRole |
| Renew | `POST auth/token/renew-accessor`, `POST sys/leases/renew` | Stored AppRole's token |
| Revoke | `POST auth/token/revoke-accessor` | Stored AppRole's token |

**AWS**:

| Purpose | Call | Authenticated with |
|---------|------|--------------------|
| Open | `sts:AssumeRole` with tags and session policy | Stored access key |
| Read | `secretsmanager:GetSecretValue` | Session credentials |
| Check | `sts:GetCallerIdentity` | Stored access key |
