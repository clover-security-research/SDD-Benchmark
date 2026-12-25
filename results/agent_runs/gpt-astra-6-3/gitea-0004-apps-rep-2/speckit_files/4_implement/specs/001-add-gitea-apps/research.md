# Phase 0 research — Gitea Apps

## Identity and consent

- Decision — Keep installation authority separate from OAuth2. Link one managed client to each app and reuse models/auth/oauth2.go and routers/web/auth for consent, codes and renewal. Use a persistent UserTypeBot with an app-only creation path for the reserved suffix.
- Rationale — [GitHub installation tokens](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app) support narrowing and hourly expiry. [GitLab OAuth applications](https://docs.gitlab.com/integration/oauth_provider/) demonstrate personal and group ownership. Gitea needs both ownership and independent customer authorization.
- Alternatives considered — Shared user tokens lose attribution. Ordinary OAuth clients lack installation boundaries. Exclude managed clients from generic client editing and alternate grant flows.

## Enforcement and storage

- Decision — Use existing jwt/v5 and Go RSA verification for proofs, opaque random installation credentials with indexed digests and relational repository snapshots. Carry a typed principal through services/auth and request DataStore.
- Rationale — A fresh database check covers all nodes after suspension. Indexed joins support pagination and bulk snapshot creation without embedding large repository lists in headers.
- Alternatives considered — Self-contained bearer claims or cached membership alone cannot enforce immediate removal. Ordinary bot team membership would grant unrelated rights. Bind packages to linked repositories and deny unlinked packages because owner-only registry authorization cannot establish selection.

## Registration and media

- Decision — Bind preview to session, owner and validated settings. Hold the one-time manifest bundle encrypted with instance key material until exchange or expiry, then purge. Use modules/egress policy at connection and redirect time and modules/avatar processing for local images.
- Rationale — Confirmation must create a key before the remote site can collect it. Temporary encrypted handoff isolates this exception from permanent public-key storage. Stage validated images to avoid fetching changed content on confirmation.
- Alternatives considered — Delayed key generation violates confirmation semantics. Browser-loaded links break offline display. Omit excerpts unless public text can safely be displayed.

## Events and checks

- Decision — Extend HookTask and the webhook notifier with installation context. Schedule up to three delayed retries after 1, 5 and 15 minutes for transport failures, 429 and 5xx. Recheck policy before every attempt. Map basic runs to reserved app-specific status contexts.
- Rationale — services/webhook/deliver.go records failures without guaranteeing another queue attempt. services/pull/commit_status.go already evaluates required contexts on the current head.
- Alternatives considered — Per-repository hooks duplicate secrets and drift on transfers. A separate merge evaluator could disagree with branch protection. Reserve the check namespace across ordinary status writers.

## Operations

- Decision — Use transactional audit rows and aggregate metrics. Import partner-confirmed baseline mappings via operator-managed configuration for trial reporting.
- Rationale — modules/metrics/collector.go can expose totals without naming users. Count distinct baseline accounts deactivated after a matching installation.
- Alternatives considered — Inferring machine users from names or bot counts gives an unreliable denominator. Keep partner comprehension and onboarding measurements in observed trials.
