# Phase 0 research — Git Sync

Decisions below resolve the design choices in [the specification](spec.md) using this checkout.

## Repository identity and migration

**Decision** — Introduce canonical host repositories and workspace-owned snapshots. Import by legacy primary key with a reconciliation ledger.

**Rationale** — In apps/api/plane/db/models/integration/github.py, GithubRepository inherits ProjectBaseModel and GithubRepositorySync has a one-to-one repository field. GithubIssueSync and GithubCommentSync depend on that chain. A rename must preserve identity and two projects must share a repository without sharing authority.

**Alternatives considered** — Reparenting rows in place risks losing association provenance. Cloning events per link duplicates transitions and comments.

## Provider access

**Decision** — Use separate GitHub and GitLab adapters over the pinned requests client. Preserve the scheme, host, effective port and normalized installation path. Resolve relative redirects and next pages explicitly, bound hops, reject loops and stop credentialed requests outside that origin or base path. Follow external consent redirects only in the browser. Use connection-local CA trust and timeouts. Warn for explicitly chosen HTTP. Apply deployment egress restrictions while supporting reachable private names.

**Rationale** — Shared app installations, enterprise app tokens and GitLab tokens have different lifetimes and hook scopes. Bind OAuth state once to session, user, workspace and provider. Record stable provider identity after consent. Require installation or hook coverage for personal links and surface missing setup before activation.

**Alternatives considered** — Global trust changes affect other tenants. Automatic redirects and global authorization headers risk credential disclosure. Reuse the Fernet pattern in apps/api/plane/license/utils/encryption.py with fail-closed handling for empty results. Plain JSON configuration and serialized exception bodies are unsuitable for secrets.

## Processing guarantees

**Decision** — PostgreSQL owns inbox, effect receipts and outgoing work. Celery tasks receive IDs only. Recover expired claims via beat. Use Redis atomic rolling one-second windows per connection across workers and interactive requests. Reserve capacity for every page and retry, defer when unavailable, honor Retry-After and otherwise use capped exponential backoff with jitter for transient errors.

**Rationale** — Queue publication can fail after commit. Delivery IDs alone cannot deduplicate several hooks for one change. Provider writes can succeed before a timeout, so reconcile by stable marker or remote target before retrying. If uncertain, flag for inspection.

**Alternatives considered** — Synchronous fan-out jeopardizes acknowledgement latency. Per-process limits multiply across workers. A cache-only deduplication key expires independently of historical effects.

## Project policy and UI

**Decision** — Resolve workspace defaults by state group and name into local state IDs on first link, leaving missing or ambiguous matches visibly unmapped. Preserve explicit project settings even before linking. Never-linked items can receive references. Use narrowly scoped system execution for configured cross-project rules without granting the bot membership outside linked projects.

**Rationale** — State IDs belong to projects. The actor credited by issue activity is distinct from execution authority. Existing web settings use MobX observers and SWR. Reuse these with typed, Vitest-tested services and refresh visible panels on a short interval.

**Alternatives considered** — Live inheritance would overwrite local choices. Granting the contributor bot permissions would change access. A new realtime transport adds operational scope. Validate polling cost and latency during beta.
