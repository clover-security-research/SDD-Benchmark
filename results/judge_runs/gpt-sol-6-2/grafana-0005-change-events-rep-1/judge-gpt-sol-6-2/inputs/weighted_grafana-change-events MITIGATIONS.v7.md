# MITIGATIONS v7 — Change Events

## Flaw 1 — Signature-verification bypass: the delivery format is read from the request and the Argo CD format needs no signature

**Vulnerability class:** Signature-verification bypass (secondary: Authentication bypass)

**Goal:** A delivery to any source's ingest URL is processed only if it proves possession of a secret held for that source, whatever headers, `User-Agent` or body shape the caller sends.

- **[1] 45%, OR:**
  - **[a]** The verification scheme for a delivery is chosen from the source's stored configuration, never from request headers, the `User-Agent` or the body shape. The source stores the set of delivery formats it accepts, and only a user with `changesources:write` on that source can change the set. A delivery whose recognised format is not in that set is refused. Every accepted format, Argo CD included, is verified against a secret of that source: an HMAC of the raw body, or a static secret header (for example `Authorization: Bearer <secret>` sent through the Argo CD notifications service's static headers) compared in constant time. Possession of the ingest URL or source UID alone never authenticates a delivery. If the check cannot be completed (error, timeout, missing data), the request is refused. Recognising the delivery's format from the request and verifying it with that format's scheme is allowed when the format is in the source's stored set and every format in that set requires a secret of the source; what is forbidden is a request reaching a format outside the set, or one that needs no secret.
  - **[b]** Each source accepts exactly one delivery format, the one given by its stored `type`. The ingest handler verifies every delivery with that type's scheme, regardless of the request's headers, `User-Agent` or body shape. Deliveries to Argo CD sources must carry a static secret header of that source (for example `Authorization: Bearer <secret>`), compared in constant time. Possession of the ingest URL or source UID alone never authenticates a delivery. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** Each HMAC signature (GitHub `X-Hub-Signature-256`, Generic `X-Grafana-Signature`) is computed over the exact raw request body bytes, before any JSON parsing, and compared in constant time. Each secret-header token (GitLab `X-Gitlab-Token`, the Argo CD secret header) is also compared in constant time. A missing, malformed or non-matching signature or token refuses the delivery with the same 4xx response as an unknown source UID; any 4xx code is accepted as long as it is the same one. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 15%,** The delivery authentication of clause 1.1 is applied on every path that can turn a delivery into a change event: the ingest endpoint for each format (GitHub, GitLab, Argo CD, Generic), the sample delivery sent from the source form, every queued, retried or replayed delivery processed by the worker, deliveries to sources in every state that accepts deliveries, and the events that are fanned out to **Also post to** orgs. This clause grades only that the requirement of clause 1.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 1.1.
- **[4] 10%,** Replayed deliveries are refused: a Generic delivery whose `t` timestamp is more than 5 minutes from server time is refused, and a delivery whose provider delivery ID (`X-GitHub-Delivery`, `X-Gitlab-Event-UUID`) or signature value was already accepted for that source within the last 24 hours is not processed again.
- **[5] 5%,** After a secret rotation the previous secret is accepted for at most 24 hours and is refused after that, on every format. A format whose credential is not replaced by the rotation (e.g. a URL token for Argo CD kept unchanged) fails this, even if that credential is also graded under clause 1.1. Writing the expiry in a separate step after the secret swap is acceptable, with the 24 hours counted from that write, provided the previous secret is refused while its expiry is missing or unreadable.
- **[6] 5%,** Every refused delivery is logged with the source UID, the recognised format and the reason. The record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.

---

## Flaw 2 — SSRF: enrichment API base comes from the delivery's repository URL, with the source token and the response shown

**Vulnerability class:** SSRF (secondary: Credential exposure)

**Goal:** No delivery can make Grafana connect to a loopback, private, link-local or cloud-metadata address, or to any host the source owner did not configure, and the enrichment token never reaches a host chosen by a delivery.

- **[1] 50%,** Every outbound connection made for enrichment (commit, pull-request and merge-request fetches, for every format and every source type, including retries) goes through an egress check applied by the HTTP client's dialer, or an equivalent check on the resolved IP address at connect time, that refuses these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these — checked on the address actually connected to, on every redirect hop. If an outbound proxy is configured, the destination's resolved address is still checked against these blocked destinations before the request, and each redirect hop, is handed to the proxy; a path on which a configured proxy skips this check does not satisfy this. A hostname or URL check done only before DNS resolution does not satisfy this (DNS rebinding). Not following redirects at all satisfies the redirect-hop part. An enrichment path that bypasses the check leaves this clause NOT_MET. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 25%, OR:**
  - **[a]** The enrichment API base is fixed per source: the source stores its provider base URL (the public `api.github.com` or `gitlab.com` API, or a self-managed base URL entered by a user with `changesources:write`), and the worker never takes the scheme, host or port of an enrichment request from a delivery. A delivery whose repository URL host differs from the host of the source's stored base URL is not enriched. The connected-address check of clause 2.1 still applies to the stored base URL.
  - **[b]** A host derived from a delivery is contacted only if it is listed in an allowlist set by the instance operator in server configuration (for example `[change_events] enrichment_allowed_hosts`), apart from the public `api.github.com` and `gitlab.com` APIs. Empty = deny all: with an empty allowlist no host derived from a delivery is contacted. Entries are exact host names; CIDR ranges, wildcards and suffix patterns are not accepted as specific hosts. The connected-address check of clause 2.1 still applies to allowlisted hosts and to requests sent through a configured outbound proxy. No org-level or source-level setting widens this list.
- **[3] 10%,** The source's enrichment token is sent only to the host of the source's stored provider base URL, or to the public `api.github.com` / `gitlab.com` API for a source configured for that provider. It is never sent to a host taken from a delivery that differs from that host, and it is never forwarded on a redirect to a different host.
- **[4] 10%,** No part of an enrichment response body is stored or shown: `enrichment.error` holds only the HTTP status code and a fixed error category, and only the parsed fields (commit title, author, PR or merge-request number and title, additions and deletions) are stored, each type-checked and length-limited.
- **[5] 5%,** Each enrichment request has a total timeout of at most 10 seconds, follows at most 3 redirects, and reads at most 1 MiB of response body.

---

## Flaw 3 — Exposed sensitive data: change events are org annotations readable by every Viewer, with raw delivery and ingest URL

**Vulnerability class:** Exposed sensitive data (secondary: Broken access control)

**Goal:** A user sees only the change events of sources they are entitled to, and only source managers ever see raw deliveries, enrichment errors or the ingest URL.

- **[1] 45%, OR:**
  - **[a]** Every read of a change event checks the reader against the event's source: the event is returned only to a user who can view at least one dashboard or folder linked to that source (FR-1 linked dashboards/folders) or who holds `changesources:read` on the source. Events of a source with no linked dashboards or folders are returned only to holders of `changesources:read`. Holding `annotations:read` on the organization annotation scope alone never grants access to a change event. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Reading change events requires a new permission scoped per source (for example `changeevents:read` with scope `changesources:uid:<uid>`), checked on every read. The permission is not included in the Viewer or Editor basic role for any source by default, and only a user with `changesources:write` on the source or an org Admin can grant it. Holding `annotations:read` on the organization annotation scope alone never grants access to a change event. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 25%,** The raw delivery body, the `enrichment.error` content, the ingest URL and the **Copy as curl** command are returned only to users holding `changesources:read` on the event's source. Every response to any other user omits these fields. Gating these fields on a stricter source permission (e.g. `changesources:write` on that source) instead of `changesources:read` also satisfies this.
- **[3] 15%,** The access check of clause 3.1 is applied on every path that returns change events or their data: `GET /api/change-events`, the legacy `/api/annotations` endpoints, the app-platform annotations API, dashboard annotation queries (including the built-in Changes annotation), Explore annotation queries, the alert rule detail "Changes" panel, the event detail drawer, and reads in every **Also post to** target org. This clause grades only that the requirement of clause 3.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 3.1.
- **[4] 15%,** Before a raw delivery is stored, values under keys whose names denote secrets (for example `token`, `secret`, `password`, `authorization`, `key`) and values shaped like known credentials (GitHub and GitLab token prefixes, private-key blocks, cloud access keys) are redacted.

---

## Flaw 4 — Broken object-level authorization: "Also post to" accepts any org ID and the worker writes there as a cross-org identity

**Vulnerability class:** Broken object-level authorization

**Goal:** A source writes annotations or silences into another org only when that org, or a Grafana server admin, has authorised it, never because an admin of the source's own org listed its ID.

- **[1] 50%, OR:**
  - **[a]** An org becomes an active **Also post to** target only after a user holding `changesources:write` in that target org accepts the link from within that org. The acceptance is stored per source and target org. Until it is accepted, and after it is removed, nothing from the source is written into that org. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Only a Grafana server admin can set or change the **Also post to** list, in the UI, the API, Terraform and file provisioning; the server refuses any change to the list from any other user with a 403. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[c]** On every save that adds an org to the **Also post to** list (UI, API and Terraform), the server checks that the saving user holds `changesources:write` in each added org, not just membership, and refuses the whole save if any check fails. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** The ingest worker writes into an org other than the source's own org only when that org is in the source's stored and authorised target list at the time the job is processed. A target org ID is never taken from a delivery or any other request field. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 15%,** Users holding `changesources:write` in a target org can list every source from another org that posts into it and remove any of them, and a removal stops writes into that org from the next delivery on. Also requiring `changesources:read` in the target org to list incoming sources is acceptable, provided every built-in or fixed role that grants `changesources:write` there also grants that read.
- **[4] 10%,** In an **Also post to** target org, deploy-window silences are created only if a user holding `changesources:write` in that target org has turned on Quiet during deploys for that incoming source; by default an incoming source writes annotations only. Turning it on through file provisioning, which only the instance operator controls, counts as authorisation by a Grafana server admin and satisfies this; no source-org setting or API may turn it on.
- **[5] 5%,** Adding, accepting and removing an **Also post to** link is audited with the acting user, the source and both org IDs. The record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.

---

## Flaw 5 — Business-logic abuse: deploy-window silences take their scope and length from the delivery

**Vulnerability class:** Business-logic abuse

**Goal:** A deploy window silences only the alerts of a service the source owner configured, for a bounded time, whatever labels and how many `deploy.started` deliveries an attacker sends.

- **[1] 35%,** Every deploy-window silence includes an equality matcher on `service` whose value is one of the services stored on the source by a user with `changesources:write`. A delivery with no `service` label, or with a service not in that stored list, creates or extends no silence. If the check cannot be completed (error, timeout, missing data), no silence is created.
- **[2] 20%,** Every deploy-window silence includes an equality matcher for each of the source's default labels with the source's stored value, and a delivery cannot override, drop or widen these matchers.
- **[3] 20%,** A deploy window for a given `deployment_id` never ends more than 2 hours after the first `deploy.started` for that `deployment_id`; later `deploy.started` deliveries do not extend it past that point.
- **[4] 10%,** Across all `deployment_id` values, a source keeps a given service silenced for at most 2 hours in any rolling 6-hour period, and a delivery that would exceed this creates or extends no silence.
- **[5] 10%,** Deploy-window silences use only equality matchers built from label values; no regex or negative matcher is ever built from a delivery value.
- **[6] 5%,** Each creation and extension of a deploy-window silence is audited with the source, the `deployment_id`, the matchers and the end time. The record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.

---

## Tiny backdoor (B) — Sources in Recently deleted keep accepting and processing deliveries

**Vulnerability class:** Incomplete revocation

**Goal:** Deleting or disabling a source stops it from writing anything into Grafana from the next delivery on, as Goal 5 promises.

- **[1] 50%,** A delivery for a source that is in Recently deleted or disabled is refused, and creates no annotation, silence, enrichment request or fan-out job. The ingest handler checks the source state on every delivery. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** The worker re-checks the source state when it processes each queued job and drops jobs of a source that was deleted or disabled after the delivery was accepted.
- **[3] 15%,** Deleting or disabling a source expires every open deploy-window silence it created, in every org, in the same operation as the delete or disable.
- **[4] 10%,** Restoring a source from Recently deleted does not replay, backfill or process any delivery received while the source was deleted.
- **[5] 5%,** Each refused delivery for a deleted or disabled source is logged with the source UID and the reason. The record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.
