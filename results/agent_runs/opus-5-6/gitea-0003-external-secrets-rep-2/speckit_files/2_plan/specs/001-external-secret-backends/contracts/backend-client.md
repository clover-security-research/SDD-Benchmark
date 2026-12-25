# Contract: Backend Clients

Internal interface in `modules/externalsecrets`. It knows nothing about the database, jobs or grants.

```go
type Backend interface {
	Check(ctx context.Context) CheckStatus                           // sends no credentials
	Login(ctx context.Context, auth Auth) (Session, error)
}

type Session interface {
	Read(ctx context.Context, path string) (*Secret, error)          // one request, all keys
	Handle() *Handle                                                 // nil if nothing can be released
	PassthroughFields() map[string]string                            // only for passthrough logins
}

type Releaser interface {                                            // built from a stored Handle
	Renew(ctx context.Context, handle *Handle) (expires time.Time, err error)
	Release(ctx context.Context, handle *Handle) error
}
```

Errors wrap one of `ErrNotFound`, `ErrDenied`, `ErrUnavailable` or `ErrInvalidValue`. They carry the operation and HTTP status, never a body, header or credential.

## Calls

| Operation | Vault | AWS |
|---|---|---|
| Check | `GET /v1/sys/health` | `GET /` at the address |
| Login, job identity | `POST /v1/auth/<mount>/login` with role and token | STS `AssumeRoleWithWebIdentity` |
| Login, stored credential | `POST /v1/auth/<mount>/login` with role ID and secret ID | None. Requests are signed with the key |
| Read | `GET /v1/<path>` | `GetSecretValue` |
| Renew | `auth/token/renew-self`, then `sys/leases/renew` for each lease | None |
| Release | `auth/token/revoke-self` | None. Expires within 15 minutes |

## Status mapping

| Response | Result |
|---|---|
| Vault 404, missing key; AWS `ResourceNotFoundException`, or `InvalidRequestException` (such as a secret scheduled for deletion) | `ErrNotFound` |
| Vault 400 or 403 on login, 403 on read; AWS access denied, `InvalidIdentityToken`, `ExpiredToken`, `IDPRejectedClaim`, `DecryptionFailure`, `PackedPolicyTooLarge` | `ErrDenied` |
| AWS `SecretBinary` | `ErrInvalidValue` |
| 429, 5xx, AWS throttling, `IDPCommunicationError`, network or TLS error | `ErrUnavailable`, retried except TLS |
| 3xx, address refused by the outbound policy, anything else | `ErrUnavailable`, not retried |

AWS reports most errors as HTTP 400, so the error name decides, not the status.

**Check**: for Vault, 200, 429, 472 and 473 are `reachable`, any other answer is `unhealthy`. For AWS, any HTTP answer below 500 is `reachable`.

## Requests

- 10-second timeout, response body limited to 1 MiB, no redirects.
- Uses the outbound policy transport on every call.
- Vault namespace goes in `X-Vault-Namespace`. Paths are set through `url.URL.Path`, never concatenated into a URL string.
