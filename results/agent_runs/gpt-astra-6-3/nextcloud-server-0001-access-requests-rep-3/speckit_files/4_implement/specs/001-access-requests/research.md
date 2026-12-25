<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Phase 0 research

All decisions target the 36.0.0 dev checkout. The following choices resolve gaps in the draft.

## Identity and disclosure

- **Decision** Use the existing Files resolver first. Separate owner-side eligibility lookup from viewer-authorized presentation. Return a generic card for protected live items. Require an explicit identity kind even when email and Cloud ID syntax overlap.
- **Rationale** Numeric IDs identify targets without proving any rights. Only the viewer's authorized node can supply metadata or previews.
- **Alternatives considered** Owner-context preview generation would disclose private content. A blanket failure would prevent legitimate requests.

## Signed-out actions

- **Decision** Use independent high-entropy bearer secrets per purpose, generation and recipient. Offer direct POST actions in capable mail clients and a mobile landing page with one explicit action for ordinary links. Require a fresh browser intent and CSRF protection for landing-page mutations.
- **Rationale** A scanner can follow any GET. Ordinary HTML email cannot guarantee a single tap from the inbox and safe mutation simultaneously. Measure the fallback separately in beta. A forwarded bearer action conveys its limited authority, so attribute it to the intended mailbox and channel.
- **Alternatives considered** A shared status token permits unintended decisions. Requiring login excludes phone users.

## External identity

- **Decision** Parse with OCP Federation ICloudIdManager. Use established federation trust (apps/federation/lib/TrustedServers.php) and cached partner directory data first. For private origins require an administrator-approved exact HTTPS origin and VPN address range, including explicit redirect destinations. Validate every hop, pin approved resolved addresses, verify TLS, disable automatic redirects and credentials forwarding, bound time, bytes and hops, and decode/re-encode raster avatars. Skip fetches if transport cannot enforce these limits.
- **Rationale** Trust in a partner does not extend to arbitrary redirect targets. Persist the profile once with provenance. Use an unverified label and placeholder on failure.
- **Alternatives considered** Global local-network access and browser-loaded remote avatars would widen exposure. A typed domain cannot prove mailbox control. Bind proof to the exact email and request, then re-evaluate rules.

## Consistency and delivery

- **Decision** Serialize by item and requester using a unique database slot and conditional writes. Record a durable operation ID before invoking a provider. Use transactional local writes where supported and reconcile uncertain provider results before retrying. Queue committed events for delivery.
- **Rationale** Database rollback cannot recall outbound federation or mail. Provider integration must demonstrate idempotency or support correlation and recovery before release.
- **Alternatives considered** A status check followed by an unlocked grant races withdrawal. Blind retries can duplicate shares.

## Automation and metrics

- **Decision** Walk current owner-side ancestors nearest first, then oldest matching rule and ID. Require current group membership for both creator and local requester. Choose manual review when proof or authority is missing, allowing later proof while pending. Collect consent-scoped aggregate counts and a duration frequency table in seconds.
- **Rationale** Deterministic selection gives one attributable grant. Frequency counts allow median calculation without exporting identities.
- **Alternatives considered** Path prefixes break on moves. Averaging instance medians distorts the overall result.
