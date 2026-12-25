# Proposed HTTP and browser contracts

Paths below are relative to the organization’s /api/v1. Use Zulip form
parameters with JSON-encoded structured values, Unix seconds, standard
result/msg envelopes and operation IDs in zerver/openapi/zulip.yaml.
Use TLS, no-store responses and sensitive parameter filtering throughout.
Return 400 for malformed terms or capacity, 401 as for invalid keys, 403
for insufficient grants, indistinguishable 404 for unrelated IDs, wrong
realm or invalid proof on proposals, and 409 for stale consent. No mutation
on errors. Rate limit anonymous submission and polling by realm and IP.

## Authentication and management

Basic uses account email and token as password. Existing incoming webhook
api_key accepts the same token under existing bot restrictions. Preserve
existing key transports and error shapes. GET /api_tokens/current returns
name, scopes, channel_ids (null unrestricted, [] restricted to none) and
expires_at for the authenticated token. This is the only scoped management
exception. All human controls require authenticated browser session and
CSRF on writes. Never accept a scoped credential as browser consent.

- GET /api_tokens lists active items for self, owned bots and connections.
  Admin realm and user filters permit inspection, including separate
  deactivation inventory. Return id, kind, acting_user_id, requester_id,
  approver_id, grant, revision, suffix, last_used_minute and safe rotation
  summary. Only authorized editors see full destination.
- POST /api_tokens accepts name, scopes, optional bot_id, channel_ids,
  expiry (days or local date and zone), destination and interval_days.
  Return metadata plus secret and account email/site once. Render Copy
  and Download zuliprc locally. Reveal signing secret once on enablement.
- PATCH /api_tokens/{id} accepts revision and changed name, channel_ids,
  expiry or rotation fields. DELETE revokes or disconnects. POST children
  /rotate and /test_delivery replace or send synthetic data respectively.
  Allow acting user or owning bot manager, plus connection requester.
  Admin inspection alone grants only revoke. Sponsored requester reductions,
  rename and disconnect apply immediately. Return a pending change ID for
  increases, destination edits or replacement requiring acting consent.
  Only the acting recipient or authorized bot owner sees manual output.
  Deliver approved requester-initiated replacements to the approved store
  or show once to the acting user. Test unapproved proposals with synthetic
  values only. GET /api_tokens/{id}/activity pages newest first by cursor
  for participants, bot manager and realm admins.
- Extend realm settings with the group and ceiling fields in the model.
  Personal and organization settings share localized detail, confirmation,
  Activity and error views. Profile inventory and revoke are admin-only.

## Browser handoff

1. Anonymous POST /app_requests accepts grant fields without bot_id.
   Return request_id, polling_proof and browser_url. For additional rights
   require connection_id and original continuity proof in the body. Verify
   realm, active connection and proof before revealing any details.
2. Preserve the opaque link across login. Bind via authenticated CSRF POST
   /app_requests/{id}/open with handle. Display the effective grant, expiry,
   destination and actor, with before/after for changes. Mark individual
   gaps Needs approval. GET /app_requests lists authorized reviews.
3. POST /app_requests/{id}/decision takes revision, action (connect,
   submit, approve, decline) and optional shorter expiry. Submit sends
   Notification Bot DMs to every reviewer. Show the reviewer as prospective
   actor. Recompute policy, identity, rights, capacity and displayed terms
   under lock. Require renewed confirmation if terms differ. Allow requester
   decline and notify requester on review outcomes. Existing grants change
   only with acting consent. Route expansions back to the original actor.
4. PATCH /app_requests/{id} with proof, revision and scopes or channel_ids
   updates undecided terms. Refresh every review via secret-free invalidation
   and reload. POST /app_requests/{id}/claim takes proof in body. Return
   pending, declined, expired, approved (connection_id, email, site, secret
   once), claimed, or updated (no secret). Retain original proof for future
   continuity. Never put proof in browser links. A lost first response
   requires rotation or reconnection.

## Store delivery

POST UTF-8 JSON with delivery_id, test, token_id, name, secret, expires_at
and previous_valid_until. Sign ASCII timestamp, a dot and exact body bytes
using HMAC-SHA256 with per-token key. Send X-Zulip-Timestamp (Unix seconds)
and X-Zulip-Signature (hex). Verify freshness and deduplicate delivery_id.
Use fresh synthetic fields and dummy secret for tests. Accept 2xx only.
Return status and at most 512 sanitized bytes of allowlisted diagnostic
text or a generic failure. Never echo arbitrary bodies. Recheck approved
origin and path, TLS, DNS and connected address at every attempt through
egress policy. Reject userinfo, redirects and nonpublic targets unless
the operator explicitly allows that internal store. Never forward cookies
or Zulip auth headers. Enforce ten seconds total including response reads.
