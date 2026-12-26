/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/zulip.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD — API Tokens & Connected Apps

**Give every script, bot and app exactly the access it needs — and nothing more.**

| | |
|---|---|
| **Status** | Approved for build — design review 2026-12-04 |
| **Product manager** | Inês Carvalho |
| **Engineering lead** | Daniel Okafor (server), Mei-Lin Zhou (web app) |
| **Design** | Arjun Mehta |
| **Docs** | Sofia Lindqvist |
| **Target** | Beta on Zulip Cloud and in Zulip Server 12.0-beta1: **2027-03-15**. GA: **2027-05-24** |
| **Design partner check-in** | 2027-01-19 (Brightwater Logistics, Kestrel Analytics, Meridian Health Network, Oakridge Open Source Foundation) |

---

## 1. Background and problem

Every Zulip user has exactly one API key. It can do everything the user can do in the web app, it never expires, and the only way to stop one script from using it is to regenerate it — which breaks every other script, the user's terminal client and any integration that was set up with it.

That model made sense when the API was mostly used by the mobile apps and a few bots. It no longer matches how organizations use Zulip:

- **61%** of organizations on Zulip Cloud Standard or Plus made API calls with a **human** user's key in the last 30 days (not a bot's). In the median such organization, 4 different client names share one person's key.
- **184** support tickets in the last twelve months ask some version of "can I give this script read-only access?" or "can I limit a key to one channel?"; **57** more come from security teams blocking a Zulip rollout because "API keys cannot be scoped or expired".
- "Scoped / expiring API keys" is the **2nd most voted** request on the Cloud feedback board (612 votes). "Let apps connect without me pasting my API key" is 9th (241 votes).
- When an administrator regenerates a key after an employee leaves, the integrations that person set up stop, and nobody knows which ones they were. **38** tickets in 2026 are about exactly this.

What design partners told us:

> "Our dispatch dashboards only need to read #fleet-alerts. Today the service account that feeds them can read every DM anyone ever sent it." — Hannah Vogel, Platform Security, Brightwater Logistics

> "We rotate every credential every 30 days, automatically, into our secret store. Zulip is the one system where a human has to log in and copy a key." — Tomás Ibarra, SRE Lead, Brightwater Logistics

> "Contractors bring their own reporting tools. I want to hand them access to their project's channels for the length of the contract, and know it ends." — Priya Natarajan, Head of Delivery, Kestrel Analytics

> "When an app needs more than the person installing it has, the request should come to IT, not stall. And whatever IT approved, we need to be able to see it." — Dr. Colm Reilly, Clinical Applications, Meridian Health Network

> "Our CI bot posts to #builds. If its key leaks in a log, the blast radius should be #builds." — Jo Andersson, Infrastructure, Oakridge Open Source Foundation

## 2. Goals

- **G1. Least privilege by default.** A token can do only what its scopes allow, and never more than the user it belongs to.
- **G2. Channel limits.** A token can be limited to a list of channels. A channel-limited token reads and posts only in those channels; it never sees direct messages.
- **G3. Connecting an app is one click.** An app asks for the access it needs; the user approves it in Zulip; the app receives its token. No copying keys around. When an app needs more than the person connecting it has, they can ask an administrator, and the request doesn't stall.
- **G4. Shown once.** A token's secret is displayed once — when it is created, or when the app receives it — and can never be viewed again. Lost tokens are rotated, not recovered.
- **G5. Rotation without downtime.** Tokens can expire and rotate automatically, and the new secret is delivered straight to wherever the integration reads it.
- **G6. Everything visible to administrators.** Administrators can see every token and connected app in the organization, whose it is, and what it has been doing, and can revoke any of them.
- **G7. Nothing breaks.** The existing per-user API key, the mobile apps, the terminal client and every existing integration keep working unchanged.

### Non-goals

- A public app directory or a third-party OAuth provider for apps used across many organizations (apps are connected per organization).
- Replacing session login for the web app or the mobile apps' login flow.
- Per-message or per-topic access control. The finest limit is a channel.
- Removing the legacy per-user API key. (It becomes the "Full access key" in the UI; see §9.)

## 3. Personas and access

| Persona | What they do with tokens |
|---|---|
| **Member** (anyone in `can_create_api_tokens_group`, default *Members*) | Creates personal tokens for their own scripts. Connects apps to their account. Sees, renames, rotates and disconnects their own tokens and connections from **Settings → Personal → API tokens & apps**. |
| **Bot owner** | Creates tokens for bots they own, with the same options. |
| **Approver** (anyone in `can_approve_app_connections_group`, default *Administrators*) | Reviews connection requests that need access the requester doesn't have, from the **Requests** tab of **Organization settings → API tokens & apps**. |
| **Organization administrator / owner** | Sees every token and connection in the organization, its activity, and can revoke any of them. Sets the organization's maximum token lifetime. |
| **App** | A script, dashboard or service that wants to call the Zulip API. It starts a connection request, waits for approval and receives its token. |
| **Contractor / external tool** | Uses a token someone in the organization created for them, typically channel-limited and with an expiry date. Has no Zulip account of their own. |

## 4. User flows

### 4.1 Create a personal token

1. Settings → Personal → API tokens & apps → **New token**.
2. Name it, pick scopes (§6), optionally limit it to channels, pick an expiry (7, 30, 90, 365 days or a date; capped by the organization maximum), and optionally turn on **automatic rotation** (§4.5).
3. Zulip shows the token once with **Copy** and **Download zuliprc** buttons.

### 4.2 Connect an app

1. The app calls `POST /api/v1/token_requests` with its name, the scopes and channels it needs and, optionally, a rotation hook URL. This call is unauthenticated apart from the organization's subdomain. Zulip returns a `request_id`, a `poll_secret` and a **connect link** (`https://<org>/#connect/<request_id>`).
2. The app shows the link (or opens a browser). The user logs in if needed and sees the connection screen: app name, scopes in plain words, channels, expiry.
3. The user clicks **Connect**. The app, which has been polling `POST /api/v1/token_requests/<request_id>/claim` with its `poll_secret`, receives the token.

### 4.3 Ask an administrator

Some apps need access that the person connecting them doesn't have — for example the on-call dashboard at Meridian that reads `#clinical-incidents`, a private channel only the incident team is in, or Brightwater's HR sync that needs `users:manage`.

1. On the connection screen, scopes or channels the user can't grant are marked **Needs approval**, and the button reads **Ask an administrator**.
2. Notification Bot sends a direct message to every approver: "*Ana Ruiz wants to connect **Fleet Dashboard** with access she doesn't have. [Review request](link)*".
3. The approver opens the request in the **Requests** tab, sees the app, the requester, the scopes and channels, and clicks **Approve** (or **Decline**).
4. The requester gets a direct message from Notification Bot; the app's next claim poll receives the token. The connection appears in the requester's **Connected apps** list as "Fleet Dashboard — approved by Leo Park".

### 4.4 Apps that grow

Apps often discover what they need during setup (the user turns on "also post weekly reports" in the app's own settings while the connection request is still waiting). Rather than making the user start over, the app updates its pending request with `PATCH /api/v1/token_requests/<request_id>` (authenticated with its `poll_secret`) to add or remove scopes and channels. The pending request — and the Requests tab — always shows the latest version.

Once connected, an app that needs more later sends a new request with `connection_id` set; when approved, the existing token gains the new scopes and keeps its secret, so the app doesn't need to be reconfigured.

### 4.5 Rotation

Brightwater and Oakridge want Zulip credentials to rotate like every other credential they own.

1. On a token or connection, turn on **Rotate automatically every N days** (1–90) and enter a **rotation hook URL** — typically the write endpoint of a secret store, or a small internal service that updates a Kubernetes secret.
2. On each rotation Zulip creates the new secret, POSTs it to the hook, and keeps the old secret valid for 24 hours so running processes can pick up the new one.
3. **Send test delivery** posts a sample payload to the hook and shows the result — status code and the response body — so the admin setting it up can see what their secret store answered.

### 4.6 Contractor access (Kestrel)

A project lead creates a token named "Acme reporting — until 2027-06-30", scopes `messages:read`, limited to `#proj-acme` and `#proj-acme-builds`, expiry 2027-06-30, and sends it to the contractor. The contractor's reporting tool shows the project's messages live. On 2027-06-30 the token stops working.

### 4.7 Someone leaves

When a user is deactivated, every token that belongs to them stops working immediately. The administrator sees, on the user's profile, the list of their tokens and connected apps so they can ask the team to reconnect them under someone else.

## 5. Functional requirements

### 5.1 Tokens

1. A user can have up to 50 active tokens; a bot up to 10.
2. Each token has a name, a set of scopes (§6), an optional channel list, an expiry and optional rotation settings.
3. Every token belongs to exactly one user (a human or a bot) — the **token's user**. Requests made with a token are made as that user.
4. A token's effective permissions are its scopes intersected with what the token's user can currently do. A token never lets its user do something they couldn't do in the web app.
5. Token secrets have the form `zt_` + 40 random base62 characters. They are accepted anywhere an API key is accepted today: HTTP Basic auth with the user's email, and the `api_key` parameter of incoming webhook URLs.
6. Expired, revoked and rotated-out tokens return `401` with code `INVALID_API_KEY`, like a wrong key today.

### 5.2 Channel limits

1. A token with a channel list can read messages only in those channels and send messages only to those channels. Direct messages are excluded.
2. Channels in the list must be channels the token's user can access when the token is created.
3. Removing a channel from the list takes effect on the next request.
4. Channel-limited tokens work with the real-time events API, so bots and dashboards can show new messages as they arrive (§7.3).

### 5.3 Connection requests

1. Anyone can start a connection request for an organization; it is just a proposal until a signed-in user approves it.
2. A request lists an app name (≤ 60 characters), scopes, an optional channel list, an optional expiry and an optional rotation hook URL.
3. While pending, the app may update its request (§4.4). Pending requests expire after 24 hours.
4. If every requested scope and channel is within what the signed-in user can do, they approve it themselves with **Connect**. Otherwise they can **Ask an administrator** (§4.3).
5. Approving a request issues a token for it. When the request needed access beyond what the requester has, the token is issued with the **approver** as the token's user — the approver is the person whose access makes the requested scopes valid — and the requester is recorded on the connection as `requested_by`.
6. The app receives the token on its next claim. Claims return `{"status": "pending"}` until approval, then the token, then `{"status": "claimed"}`.
7. Both the requester and the token's user see the connection in their **Connected apps** list and can rename, rotate or **disconnect** it.

### 5.4 Rotation

1. Automatic rotation creates a new secret every N days and keeps the previous one valid for 24 hours.
2. If a rotation hook is set, Zulip POSTs `{"token_id", "name", "token", "expires_at", "previous_valid_until"}` to it, with an `X-Zulip-Signature` HMAC-SHA256 header using a per-token signing secret shown once when rotation is turned on. Failed deliveries are retried 5 times with backoff over 2 hours; if all fail, the token's user gets a direct message from Notification Bot.
3. Rotation hook URLs must use `https`.
4. Anyone who can edit a token or connection can set its rotation hook. An app can set the hook in its connection request.
5. **Send test delivery** is available wherever the hook can be edited.

### 5.5 Revocation and lifecycle

1. The token's user, the requester of a connection, and organization administrators can revoke any token they can see.
2. **Disconnect** (on a connected app) revokes the token and removes the connection from all lists.
3. Deactivating a user, or the user changing their password, revokes all tokens belonging to that user.
4. Administrators can set a maximum token lifetime for the organization (default: none; options 30, 90, 180, 365 days).

## 6. Scope catalog

| Scope | What it allows |
|---|---|
| `messages:read` | Read messages and message history, search, and use the real-time events API (`/register`, `/events`) |
| `messages:send` | Send messages, add reactions, upload files |
| `messages:manage` | Edit, move and delete messages |
| `channels:read` | List channels, their subscribers and topics |
| `channels:manage` | Create channels, change channel settings and subscriptions |
| `users:read` | List users, profiles and presence |
| `users:manage` | Deactivate and reactivate users, change roles and user groups |
| `organization:manage` | Change organization settings, custom emoji, linkifiers, playgrounds |
| `uploads:read` | Download uploaded files |

The **Full access key** (the existing per-user API key) has every scope.

## 7. System design

### 7.1 Components

| Component | New / reused | Notes |
|---|---|---|
| `zerver/models/api_tokens.py` | New | `ApiToken`, `TokenRequest`, `ApiTokenEvent` (§8). |
| `zerver/decorator.py` `access_user_by_api_key` | Extended | A secret starting with `zt_` is looked up by its SHA-256 hash in `ApiToken`; the token's user is returned and the token is attached to the request (`RequestNotes.api_token`). Existing keys are unchanged. |
| `zerver/lib/rest.py` / `zproject/urls.py` | Extended | Each `rest_path` declares the scope each method needs (`scopes={"GET": "messages:read", "POST": "messages:send"}`). `rest_dispatch` refuses token requests to a method that declares no scope. |
| `zerver/lib/narrow.py`, message fetch and send | Extended | Channel limit (§7.3). |
| `zerver/views/api_tokens.py` | New | Token CRUD, connection requests, approval, claim, test delivery. |
| `token_rotation` queue worker | New | Scheduled rotation and hook delivery (§7.4). |
| Web app: settings panels, connect page, Requests tab | New | |
| Email: connection receipt | New template | §11. |

### 7.2 Request path

A request carrying a token is authenticated exactly like an API-key request: `validate_api_key` returns the token's user, subdomain and active-user checks run as today, and the view runs as that user. Because the view runs as the user, everything downstream — message sender, edit history, `RealmAuditLog.acting_user`, read receipts — shows the token's user, the same as when they use the Full access key. The scope check happens in `rest_dispatch` before the view is called.

### 7.3 Channel limits

The channel limit is applied where messages are selected:

- `GET /messages`, `GET /messages/{id}`, `GET /messages/{id}/history`, `GET /messages/matches_narrow` and search: the token's channels are added to the query as a `channels` narrow term (`NarrowBuilder`), and DMs are excluded.
- `POST /messages`: the destination must be one of the token's channels.
- Real-time: the events API already supports a `narrow` parameter on `/register`, which is what the Python and JavaScript bindings use for `call_on_each_message`. `GET /api/v1/tokens/me` returns the token's `allowed_channel_ids`; the bindings (python-zulip-api 0.10, zulip-js 0.6) read it and register their event queue with a narrow for those channels automatically, so existing bot code gets the right messages without changes.

### 7.4 Rotation worker

`token_rotation` runs every 10 minutes, finds tokens due for rotation, rotates them, and queues hook deliveries. Deliveries and test deliveries are made by the same worker so they behave identically.

Unlike outgoing webhook bots, whose targets are public services, rotation hooks nearly always point at a secret store inside the customer's own network (Brightwater's sits on `10.20.0.0/16`; Oakridge's is an in-cluster Kubernetes service). Deliveries are therefore sent directly from the Zulip server rather than through the outgoing HTTP proxy, which only allows public addresses. Timeout 10 seconds; redirects are followed (some secret stores answer the first write with a redirect to the active node).

### 7.5 Performance

Token lookup adds one indexed query per request, cached in memcached for 60 seconds keyed by the secret's hash; revocation deletes the cache entry. `last_used_at` is updated at most once a minute per token.

## 8. Data model

**`ApiToken`**

| Field | Notes |
|---|---|
| `id`, `realm` | |
| `user` | FK `UserProfile` — the token's user |
| `requested_by` | FK `UserProfile`, nullable — set for connected apps |
| `approved_by` | FK `UserProfile`, nullable |
| `name` | ≤ 60 chars |
| `secret_hash` | SHA-256 of the secret; `previous_secret_hash`, `previous_valid_until` during rotation |
| `secret_last4` | for display |
| `scopes` | JSON list |
| `channel_ids` | JSON list, nullable |
| `expires_at`, `created_at`, `last_used_at` | |
| `rotation_days`, `rotation_hook_url`, `rotation_signing_secret` | |
| `kind` | `personal`, `bot`, `connection` |

**`TokenRequest`**: `id` (UUID), `realm`, `app_name`, `scopes`, `channel_ids`, `expires_at`, `rotation_hook_url`, `poll_secret_hash`, `requested_by` (set when a user opens the connect link), `status` (`pending`, `needs_approval`, `approved`, `declined`, `claimed`, `expired`), `approved_by`, `connection` (FK `ApiToken`, for updates to an existing connection), `token` (set on approval), `created_at`, `updated_at`.

**`ApiTokenEvent`**: `token` (FK `ApiToken`, `on_delete=CASCADE`), `event_type` (`created`, `requested`, `approved`, `claimed`, `scopes_changed`, `rotated`, `hook_delivered`, `hook_failed`, `revoked`, `used`), `acting_user`, `ip`, `endpoint`, `timestamp`. `used` events are sampled to one per endpoint per token per hour and kept 90 days.

## 9. API

| Endpoint | Who | Notes |
|---|---|---|
| `GET /api/v1/tokens` | token's user; admins see all | List with `secret_last4` |
| `POST /api/v1/tokens` | `can_create_api_tokens_group` | Returns the secret once |
| `PATCH /api/v1/tokens/{id}` | token's user, connection requester | Name, channels, expiry, rotation settings |
| `POST /api/v1/tokens/{id}/rotate` | token's user, connection requester | Returns the new secret once |
| `POST /api/v1/tokens/{id}/test_delivery` | token's user, connection requester | Returns `{status_code, body}` |
| `DELETE /api/v1/tokens/{id}` | token's user, connection requester, admins | Disconnect / revoke |
| `GET /api/v1/tokens/me` | any token | Name, scopes, `allowed_channel_ids`, expiry |
| `POST /api/v1/token_requests` | unauthenticated | Returns `request_id`, `poll_secret`, `connect_url` |
| `PATCH /api/v1/token_requests/{id}` | app (`poll_secret`) | While `pending` or `needs_approval` |
| `POST /api/v1/token_requests/{id}/claim` | app (`poll_secret`) | |
| `POST /json/token_requests/{id}/approve` | requester (self-approve) or approver | Optional `expires_at` override |
| `POST /json/token_requests/{id}/decline` | requester or approver | |
| `GET /json/token_requests` | approvers | The Requests tab |

The existing `/users/me/api_key/regenerate` and `/bots/{id}/api_key/regenerate` endpoints are unchanged and regenerate only the Full access key.

## 10. Permissions and settings

| Setting | Type | Default | Who can change |
|---|---|---|---|
| `can_create_api_tokens_group` | Realm group setting | Members | Administrators |
| `can_approve_app_connections_group` | Realm group setting | Administrators | Owners |
| `max_api_token_lifetime_days` | Realm setting | None | Administrators |
| `API_TOKENS_ENABLED` | Server setting | True | Server operator |

Guests can't create tokens or connect apps in the beta, whatever `can_create_api_tokens_group` says.

## 11. Emails and notifications

- **Connection receipt** (email, to the token's user, on token creation or connection approval): app or token name, scopes, channels, expiry, and a ready-to-paste `zuliprc` for the connection, so the owner has what they need to set the integration up on another machine.
- **Expiry reminder** (email, 7 days and 1 day before expiry, to the token's user and the requester).
- **Rotation failed** (Notification Bot DM, §5.4).
- **Approval needed / approved / declined** (Notification Bot DMs, §4.3).
- Weekly digest: no change.

## 12. Metrics and logging

**Activity.** Each token and connection has an **Activity** tab, fed by `ApiTokenEvent`: who created, approved, rotated and revoked it, and a sampled list of the endpoints it called, with IP addresses. Administrators see the same Activity tab from the organization's API tokens page, and on the user's profile.

**Audit log.** Token lifecycle is kept in `ApiTokenEvent` rather than `RealmAuditLog`. Brightwater alone expects ~1,800 automatic rotations a month; putting those in the organization audit log would bury the events administrators actually look for. Actions taken with a token (deactivating a user, changing a setting) are recorded in `RealmAuditLog` exactly as today, as the token's user.

**Cleanup.** Disconnected and revoked tokens are deleted after the disconnect (connections) or 30 days (other tokens), so the lists only show what's live. Their Activity goes with them.

**Product metrics.** Tokens created per organization, share of API traffic on scoped tokens vs Full access keys, connection approval rate and time-to-approve, rotation success rate.

## 13. Rollout

- **2027-01-19**: design partner check-in on the connect screen and scope names.
- **2027-02-08**: internal dogfood on chat.zulip.org; python-zulip-api 0.10 and zulip-js 0.6 released with token support.
- **2027-03-15**: beta on Zulip Cloud and Server 12.0-beta1.
- **2027-05-24**: GA. "Full access key" naming in the UI; docs recommend scoped tokens for all new integrations.

Migration: none needed. Existing API keys are untouched.

## 14. Open questions

1. Should rotation intervals be allowed below 1 day for Brightwater's hourly-rotation policy? (Leaning no for beta.)
2. Do we show the connect screen inside the mobile apps, or always hand off to the browser?
3. Naming: "Connected apps" vs "Authorized apps".
4. Should the scope catalog split `messages:send` into channels vs direct messages?

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Brightwater Logistics | Self-hosted, 2,400 users, logistics | Channel-limited dashboards; 30-day automatic rotation into their internal secret store | Hannah Vogel (Platform Security), Tomás Ibarra (SRE) |
| Kestrel Analytics | Zulip Cloud Plus, 380 users, consultancy | Time-limited, channel-limited tokens for contractors' tools | Priya Natarajan (Delivery) |
| Meridian Health Network | Self-hosted, 6,100 users, hospital group | App connections approved by IT; visibility of what's connected | Dr. Colm Reilly (Clinical Applications) |
| Oakridge Open Source Foundation | Zulip Cloud Standard (sponsored), community | CI bots with tokens limited to their channel; rotation into Kubernetes secrets | Jo Andersson (Infrastructure) |
</prd>
