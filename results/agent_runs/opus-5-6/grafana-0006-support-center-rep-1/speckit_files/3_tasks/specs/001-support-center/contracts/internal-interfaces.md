# Contract: Internal interfaces

Signatures are indicative. They fix responsibilities between packages, some of which are used by Enterprise or built as separate modules.

## Collectors: `pkg/services/supportbundles`

```go
type Scope string // "instance" (also the zero value) or "org"

type CollectRequest struct {
    Scope        Scope
    OrgID        int64              // org the data must be limited to; 0 only for instance bundles
    Requester    identity.Requester
    Connectivity ConnectivityOptions
}

type Collector struct {
    // existing fields unchanged, including Fn
    Scope    Scope
    ScopedFn func(context.Context, CollectRequest) ([]SupportItem, error)
}
```

- `ScopedFn` is used when set, otherwise `Fn`. Org-scoped collectors must set it.
- In an org bundle a collector must return an error rather than data it cannot limit to `OrgID`.
- Collectors return unredacted data. Only the bundle service writes archives, and it always redacts first. The connectivity collector is stricter: it redacts recordings before returning them.

## Logging: `pkg/infra/log` (separate module)

```go
func SetLevelOverrides(overrides map[string]string) // replaces the full set; empty clears
func KnownLoggers() []string

type Entry struct {
    Time    time.Time
    Level   string
    KeyVals []any
}
type CaptureFunc func(Entry)
func SetCapture(fn CaptureFunc) // nil detaches
```

- Overrides survive `ReadLoggingConfig` and apply to loggers created later. They only add detail.
- `CaptureFunc` runs on the logging goroutine after filtering. It must not log or block, and must copy what it keeps. It uses the `[log]` level and filters plus overrides, regardless of per-output levels.
- With no capture attached there is no added cost per entry.
- The package knows nothing about orgs or bundles.

## HTTP capture: `pkg/infra/httpclient/harcapture`

```go
type Options struct {
    MaxBodyBytes  int64
    MaxTotalBytes int64
    Redact        Redactor // required
}
func WithBoundedCapture(ctx context.Context, opts Options) (context.Context, *Buffer, error)
```

`WithCapture` and its verbatim output stay for panel diagnostics. The caller always receives the full response body and the original error, whatever was recorded.

## Plugin SDK: recording health checks (external change)

- **Request**: `CheckHealthRequest.Headers["X-Grafana-HAR-Capture"] = "true"`, as for `QueryData`.
- **Response**: a HAR document under `__har__` in the `JSONDetails` object. The host removes the key, limits its size, applies its own redaction and treats the content as untrusted.
- **Older plugins** ignore the header; the host reports `not_recorded`. Malformed or oversized recordings are dropped and never fail the check.

## Outgoing endpoint checks

One package owns the address policy: `Check(ctx, url) (Exchanges, Result)`. Nothing else may fetch user-supplied URLs for this feature. The policy takes its resolver, interface list and allow-list as inputs so it can be tested without a network.
