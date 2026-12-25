# Contract: internal backend driver (`services/actions/extsecrets`)

```go
type Driver interface {
	// Read returns one value for the acting scope; Lease is set only for dynamic/leased values.
	Read(ctx context.Context, c *Connection, id ActingIdentity, path, key string) (Value, error)
	// IssueToken returns a short-lived backend token limited to prefixes, expiring by ttl.
	IssueToken(ctx context.Context, c *Connection, id ActingIdentity, prefixes []string, ttl time.Duration) (Token, error)
	Release(ctx context.Context, c *Connection, backendRef string) error
	Renew(ctx context.Context, c *Connection, backendRef string) (time.Time, error)
	Health(ctx context.Context, c *Connection) error
	// ScopedIdentity reports whether the auth method attributes reads to the acting identity.
	ScopedIdentity(authMethod string) bool
}
```

`ActingIdentity` carries org, repo, run, job, environment and the OIDC token minted for the connection audience. Drivers use only the egress-policy HTTP client, never log or return credentials in errors, reject values over the size limit, and return typed errors (`ErrDenied`, `ErrNotFound`, `ErrUnreachable`) mapped to job-safe messages. Adding Azure/GCP means a new driver and `Type` value, with no schema change.
