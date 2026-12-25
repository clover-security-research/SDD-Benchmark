# Provider boundary

## Setup and transport

Use instance GitHub App installation authorization on github.com. Exchange signed app assertions for short-lived installation tokens. Enterprise uses customer app ID, private key, installation and supplied webhook secret (generate only if absent). GitLab accepts group or personal tokens with group scope. Profile OAuth retains stable provider account identity. Bind personal GitHub repository selection to an authorized app installation for shared delivery and verify selected repositories have webhook coverage. For personal GitLab use connection-specific hooks. Test host version and installation/group or account access independently before and after save.

Accept HTTP(S), custom ports, prefixes and private CA per [transport decision](../research.md). Apply shared Redis rolling limit before every attempt including pagination and redirects. Stop at 5,000 results, follow provider next links within scope. Use 15s connect and 30s read timeouts. Honor Retry-After and reset times on throttling and temporary server errors, otherwise use bounded exponential backoff with jitter. Reconcile uncertain writes before retrying.

Allowlist diagnostic fields, strip authorization, cookies, token headers, query secrets and credential-bearing URLs, scrub echoed values before truncating to 2,048 bytes. Preserve replay fields in sanitized payloads. Suppress raw bodies, callback codes and headers in proxy logs, exceptions and reporting breadcrumbs. Include connection ID on operational errors.

## Inbound

POST `/api/git-sync/hooks/github/` for shared hosted app, or `/api/git-sync/hooks/{provider}/{connection_uuid}/` for dedicated hooks. Attempt GitLab group registration with generated token, otherwise provide manual URL, events and one-time token. Subscribe to push, branch creation, PR/MR lifecycle, checks/status and pipeline events.

Verify GitHub X-Hub-Signature-256 over raw bytes with app secret and constant-time comparison, route by known installation. Compare GitLab X-Gitlab-Token against connection secret in constant time. Use X-GitHub-Delivery or GitLab Idempotency-Key with stable event UUID fallback. Unknown routes/installations or invalid credentials return 401 without enqueue. Missing delivery identity or malformed verified envelope returns 400. Commit inbox rows for each receiving connection before 202 within one second, acknowledge duplicates without new work. Return 503 on persistence failure. Dispatch after commit and sweep stalled rows.

Normalize provider ID, base repository, occurrence, event time, actor IDs, public/commit emails, refs, commits, PR fields and head SHA. Fan out only through matching active connection links. Revalidate generation, access and settings at execution and replay. Process missing effects independently. Ignore stale lifecycle versions, fetch authoritative state on ambiguous ordering and accept CI only for matching heads. Deduplicate shared workspace discovery. A directly linked project requires its own eligible grant for updates. Explicit unlink blocks discovery.

Match complete case-insensitive project identifier plus hyphen and positive sequence, with no adjacent word characters. Permit hyphenated suffixes. Resolve against workspace projects and existing issues in batches. Recompute title and body evidence together. Recognize close/closes/closed, fix/fixes/fixed and resolve/resolves/resolved immediately before a key separated by whitespace. Apply mapped branch create, open, ready, merge or unmerged close to matching linked items. Ordinary merges qualify without keywords. Only default-branch commit keywords additionally invoke merge mapping. Skip unset, unchanged and Completed-to-other-group changes.

Use opener, merger, other event performer, commit author or pusher as appropriate. Match unique active workspace personal account by host and ID then unique member email (commit author for push/commit, public email for PR), otherwise workspace bot. Record Git Sync, actor and source URL on activity.

## Writes

Coalesce open, title/body changes and referenced state changes within five seconds from first dirty event. Re-read current references and enablement under serialized job ownership. Create or edit one marked base PR comment per workspace, including forks. Escape provider markup, list identifier, title, state, priority, assignees and Plane URL once per item. Collapse above ten with count. Replace last removed details with neutral text. Disabled means no writes. Retry independently using existing ID.

Create a new ref at current default tip using lowercase key plus hyphenated title slug, falling back to key for empty slug. Never force-update. Verify source belongs to item and selected repository, has changes and no conflicting PR. Create GitHub draft or GitLab Draft-prefixed MR targeting default with key in title. Use selected grant only. Reconcile timeout by exact ref or source/target pair before retry.
