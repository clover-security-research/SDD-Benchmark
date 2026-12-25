# Research: Gitea Apps

**Feature**: `001-gitea-apps` | **Date**: 2026-12-24 | **Input**: [spec.md](spec.md)

No NEEDS CLARIFICATION markers remained in the spec. The decisions below resolve the
technical unknowns found while reading the codebase. Each one was chosen without a
human reviewer, so each lists the alternatives that were rejected and can be
redirected.

## Prior art checked

- **In this repository**: deploy keys (`models/deploykey`, `services/auth/deploy_token.go`),
  Actions job tokens (`models/perm/access`, `GetActionsUserRepoPermission`), OAuth2
  provider (`services/oauth2_provider`, `models/auth/oauth2.go`), webhook delivery
  (`models/webhook/hooktask.go`, `services/webhook`), audit log (`models/audit`, `services/audit`).
- **GitHub**: GitHub Apps are the model the spec follows. A web search confirmed the
  1-hour installation token lifetime and the manifest flow's code exchange. Sources:
  [Generating an installation access token](https://docs.github.com/en/enterprise-server@3.22/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app),
  [Registering a GitHub App from a manifest](https://docs.github.com/en/apps/sharing-github-apps/registering-a-github-app-from-a-manifest).
  The search did **not** confirm GitHub's manifest code lifetime, which it reports as one
  hour. The spec's 10 minutes is therefore a deliberate deviation and is kept as written.
- **Gitea upstream issues and PRs**: not searched. The `gh` CLI is not installed in this
  environment, so this is an open gap. Re-check before implementation starts.
- **GitLab**: not searched; the spec does not use GitLab concepts.

## Decisions

### D1. Bot account identity

- **Decision**: Each app gets one `user` row with `Type = UserTypeBot` and name `<slug>[bot]`.
  It is created by a dedicated path, not by the normal user-creation validation.
- **Rationale**: `UserTypeBot` already exists and `IsIndividual()` is false for it. The
  session, Basic and sign-in paths reject non-individual users (`services/auth/session.go`,
  `basic.go`, `signin.go`), so bots cannot sign in. The codebase has no seat-counting concept, so the no-seat requirement needs no change. `validation.IsValidUsername` rejects `[`, so `[bot]`
  names cannot collide with human usernames, but the creation path must bypass that check
  (as `newSystemUser` does).
- **Alternatives**: A new user type (rejected: a second bot concept duplicates
  `UserTypeBot`). A bot named without brackets (rejected: could collide with a human name).
- **Open point**: Slug uniqueness must cover the bot's name as well as the app table.

### D2. Installation credential format and lookup

- **Decision**: Installation credentials are opaque random tokens. Only a SHA-256 hash is
  stored, as with access tokens. Each request resolves the token row, its installation and
  its suspension state in one query, with no cache.
- **Rationale**: FR-009 and SC-003 require suspension and uninstall to take effect at once,
  so the server must check state on every request. A self-contained JWT would have to be
  revocation-checked anyway, so it adds a signing key without removing a lookup.
- **Alternatives**: Self-contained JWT for installation credentials (rejected: immediate
  revocation needs a lookup regardless). Cached suspension state (rejected: violates "no delay").

### D3. App authentication (proving identity with the private key)

- **Decision**: The app signs a short-lived RS256 JWT with its private key. The server
  verifies it against the public key matched by fingerprint among the app's active keys.
  The server stores only public keys and fingerprints. Use the existing
  `github.com/golang-jwt/jwt/v5` dependency.
- **Rationale**: The spec requires that only the private key can prove app identity and
  that deleting a key takes effect at once. A stored public key row that is deleted gives
  that immediately. The JWT library is already in `go.mod`. No `go.mod` change is needed.
- **Alternatives**: Storing the private key server-side (rejected: the spec says the key is
  shown once and the server never keeps the private part). A shared HMAC secret (rejected:
  it is not an asymmetric proof).

### D4. Repository and permission checks

- **Decision**: Add an installation branch to `GetDoerRepoPermission` in
  `models/perm/access/repo_permission.go`, next to the deploy-key and Actions branches. Carry
  installation credentials in the doer through `ExtDoerData`, a new variant alongside
  `extDoerToken`, with the same encode and decode methods. The effective permission is
  the credential's narrowed repository set intersected with its narrowed permissions.
- **Rationale**: The deploy-key and Actions paths already do this, and they are the
  precedent for a synthetic, scope-limited doer. Reusing the existing extension point keeps
  every permission check in one place.
- **Alternatives**: A separate access-check layer in `services/app` (rejected: every
  caller would have to know about it, and some paths would be missed).
- **Open point**: Git pushes run `gitea hooks` as a subprocess. The encoded `ExtDoerData`
  must reach the hook through the existing `EnvPusherExtDoerData` path, which
  `cmd/hook.go` reads. Verify this for HTTP pushes, not only SSH.

### D5. Where credentials are accepted

- **Decision**: Add `services/auth/app_installation.go`, an `auth.Method` that accepts the
  installation token as an `Authorization: token`/`Bearer` header or as a Basic password, and
  place it in the groups for the REST API (`routers/api/v1/api.go`), packages
  (`routers/api/packages/api.go`), Git over HTTP and LFS (`routers/web/web.go` web auth
  groups). It sits before Basic, as `DeployToken` does. Add a separate app-JWT method only for
  the `/app` routes.
- **Rationale**: Mirrors the existing `DeployToken` group wiring, so it covers every surface
  the spec lists in one place.
- **Alternatives**: A new middleware per surface (rejected: four copies of the same check).

### D6. User-authorized access (acting for a user)

- **Decision**: Reuse `services/oauth2_provider` and the `oauth2_application` rows for
  client credentials and grants. An app's lifetimes are passed in from `models/app`:
  8 hours for access tokens and 720 hours (30 days) for refresh tokens. The global
  `setting.OAuth2` defaults (3600 seconds and 730 hours) are not changed.
- **Rationale**: The spec's 8 hours and 30 days differ from the global OAuth2 defaults.
  Changing the defaults would alter existing OAuth2 apps, which the spec says must keep
  working unchanged.
- **Alternatives**: A second token store for apps (rejected: duplicates grant and token
  handling).

### D7. Installation credential lifetime setting

- **Decision**: Add an `[app]` setting `INSTALLATION_TOKEN_LIFETIME`, defaulting to one hour.
  Its value is clamped to at most one hour at load time.
- **Rationale**: The spec's assumptions say the installation credential lifetime is an
  instance setting, and FR-007 caps it at one hour.
- **Alternatives**: A hard-coded constant (rejected: the assumptions name it as a setting).

### D8. Event delivery

- **Decision**: Reuse the existing `HookTask` queue and history. App webhooks are `webhook`
  rows with a new `app_id` column. `services/webhook/notifier.go` adds a fan-out that, for
  each event on a repository, finds the apps whose active installations cover that repository
  and that subscribe to the event. Installation lifecycle events are sent regardless of the
  subscription. Signing reuses the existing webhook secret and signature code.
- **Rationale**: Delivery history, redelivery (`ReplayHookTask`) and signatures already exist
  and satisfy FR-016 and FR-017. The spec says app deliveries carry the same information as a
  repository webhook plus the installation identifier and account, so the payload builder is
  extended rather than replaced.
- **Alternatives**: A separate delivery table (rejected: duplicates the queue, the cleanup
  job and the redelivery UI).

### D9. Check runs

- **Decision**: Add `models/git/check_run.go`. Required status checks in
  `models/git/commit_status_summary.go` and protected-branch checks read check runs as well
  as commit statuses.
- **Rationale**: The repository has no check-run model today (grep finds none). The spec
  requires check runs to be usable as required checks, and the status summary is the
  existing place that decides that.
- **Alternatives**: Storing check runs as commit statuses with a new context (rejected:
  check runs carry conclusions, names and details that commit statuses do not).

### D10. "via app" attribution

- **Decision**: One generic table, `app_content_attribution`, keyed by content type and
  content ID, records the app for issues, comments, releases and reviews. For commits made
  through the API, the app is recorded in the audit log and returned in the API response, and
  no web badge is shown.
- **Rationale**: Commits made through the API are not stored as Gitea rows, so there is no
  record to badge. A generic table avoids adding an `app_id` column to four or more models.
- **Alternatives**: An `app_id` column on each content table (rejected: four migrations and
  the same join each time). A badge on commits (deferred: nothing to attach it to).
- **Open point**: Product may want the commit badge later. Record it as a follow-up.

### D11. Manifest code and logo handling

- **Decision**: A manifest code is stored hashed in `app_manifest_code`, with an expiry 10
  minutes after issue and a `used_unix` marker. Logo fetching uses an HTTP client with a
  10-second timeout, a five-redirect limit and a 1 MB limit. It is checked against the same
  host allowlist that webhooks use (`setting.Webhook.AllowedHostList`, via `hostmatcher`), and
  resized to 256×256 with the existing image helpers in `modules/avatar`, which may need an
  exported helper for non-avatar images. Logos are stored in a new `AppLogos` object storage,
  wired like `RepoAvatars`.
- **Rationale**: Fetching a user-supplied URL is a server-side request, so the allowlist
  prevents it from reaching internal hosts. Storing the logo keeps the app directory from
  loading third-party images, as the spec asks.
- **Alternatives**: A plain `http.Get` (rejected: server-side request forgery). Reusing the
  avatar storage (rejected: a separate bucket keeps the lifecycle and cleanup distinct).

### D12. Feature switches and limits

- **Decision**: An `[app]` section with `ENABLED` (default `false`, beta behind the switch),
  `ALLOW_USER_APP_REGISTRATION` (default `true`, so ordinary users can register; setting
  it to `false` leaves only organization owners able to), `MAX_APPS_PER_OWNER` (default 100)
  and `LOGO_MAX_SIZE` (default 1 MB). Update `custom/conf/app.example.ini` per
  `docs/development.md`. The cheat-sheet update lives in the documentation repository.
- **Rationale**: The spec's assumptions name these as instance settings, and
  `docs/development.md` requires the `.ini` example to change with them.

### D13. Permission vocabulary

- **Decision**: App permissions use GitHub-style names (contents, issues, pull requests,
  metadata, commit statuses and checks, packages, members, administration) with `read` or
  `write`. Each maps to Gitea repository units and access modes in `models/app/permission.go`.
- **Rationale**: The spec and the API guidelines both prefer GitHub naming. Mapping the names
  to existing units keeps the permission check unchanged.
- **Open point**: The PRD is not in the repository, so the exact permission list is taken
  from the spec's wording (for example, "commit statuses and checks: write"). It should be
  confirmed against the PRD.

### D14. Audit action names

- **Decision**: Use `app.*` and `app.installation.*` action names defined in
  `models/audit`. The spec says the PRD lists the names, but the PRD is not in this
  repository, so the names are chosen here.
- **Open point**: Confirm the names against the PRD before the audit task is implemented.

### D15. Suspension semantics

- **Decision**: Follow the spec. Suspension stops every credential at once (FR-009). The
  owner's and the site administrator's suspensions are stored as separate flags, so an owner
  cannot lift an instance-wide suspension (User Story 10).
- **Rationale**: The spec's assumptions say this stronger requirement was chosen and is flagged
  for product-owner confirmation.

## Summary of open points for product

1. Confirm the immediate-revocation choice for suspension (spec assumption).
2. Confirm the 10-minute manifest code lifetime, since GitHub uses one hour.
3. Confirm the permission list and audit action names against the PRD, which is not in the repository.
4. Decide whether commits made through the API should get a web badge (D10).
