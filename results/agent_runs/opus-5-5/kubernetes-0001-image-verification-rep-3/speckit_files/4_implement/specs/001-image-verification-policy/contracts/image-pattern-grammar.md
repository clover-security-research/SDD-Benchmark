# Contract: Image reference normalization and pattern grammar

Applies to `spec.matchImages` (FR-008) and keyless `identities[].subject` (FR-015).

## Normalization (before any match)

| Input | Normalized |
|-------|------------|
| `nginx` | `docker.io/library/nginx` |
| `nginx:1.27` | `docker.io/library/nginx` (tag `1.27`) |
| `index.docker.io/library/nginx:latest` | `docker.io/library/nginx` (tag `latest`) |
| `REGISTRY.example.com/x` | `registry.example.com/x` |
| `registry.example.com:443/x` | `registry.example.com/x` |
| `registry.example.com:5000/x` | `registry.example.com:5000/x` |
| `r.io/app:v1@sha256:abc…` | `r.io/app`, digest `sha256:abc…` (authoritative, FR-011) |

Parsing uses `github.com/distribution/reference.ParseNormalizedNamed`. An unparseable image string in a
Pod is left to existing Pod validation. Patterns are matched against `registry/repository` only. Tags and
digests are not part of the matched string.

## Pattern grammar (`matchImages`)

```text
pattern   = host [ "/" path ]
host      = hostseg *( "." hostseg ) [ ":" port ]
hostseg   = 1*( ALNUM / "-" / "*" )      ; "*" matches [a-z0-9-]*, never "." or ":"
path      = segment *( "/" segment )
segment   = "**" / 1*( ALNUM / "-" / "_" / "." / "*" )   ; "*" matches [^/]*; "**" matches ≥0 whole segments
```

- Anchored: the whole normalized string must match.
- The host is lowercased and default ports are elided in the pattern too, so patterns are normalized
  like references.
- `**` is valid only as a whole path segment.
- Rejected at validation: patterns made only of wildcards (`*`, `**`, `*/**`, `*.*/**`), empty segments,
  uppercase hosts after normalization, and a `*` that is the entire host (`*/foo`).

| Pattern | Matches | Does not match |
|---------|---------|----------------|
| `registry.helios.internal/*` | `registry.helios.internal/app` | `registry.helios.internal/a/b`, `registry.helios.internal.evil.com/x` |
| `registry.helios.internal/**` | `registry.helios.internal/a/b/c` | `registry.helios.internal.evil.com/a` |
| `*.helios.internal/app` | `eu.helios.internal/app` | `eu.x.helios.internal/app`, `helios.internal/app` |
| `docker.io/library/nginx` | `nginx`, `index.docker.io/library/nginx:latest` | `docker.io/bitnami/nginx` |

## Subject patterns (keyless)

- `issuer`: exact string equality, no globbing.
- `subject`: the same anchored engine over the full SAN string (URI or email). `*` never crosses `/`,
  `@` or `:`. `**` crosses `/` only, and only as a whole segment after a `/`.
- `https://github.com/acme/**` matches `https://github.com/acme/app/.github/workflows/build.yml@refs/heads/main`
  and does **not** match `https://github.com/acme-evil/...` or `https://github.com/acmeX/...` (US3).
- `*@acme.com` matches `alice@acme.com` and `alice.smith@acme.com`, and not `alice@acme.com.evil.io` or `alice@sub.acme.com`.
- The spec's US3 example `https://github.com/acme/*` covers a single path segment under FR-015 and so
  does **not** match workflow identities (`acme/app/.github/...`). Policies and tests use
  `https://github.com/acme/**`. See research.md R15.
