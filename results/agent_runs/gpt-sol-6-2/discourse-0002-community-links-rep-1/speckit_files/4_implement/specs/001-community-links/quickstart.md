# Validation quickstart — Community Links

Run after implementation. Consult the [interface contract](contracts/interfaces.md) for expected permissions and peer messages and the [data model](data-model.md) for expected identity and lifecycle records.

## Set up two development sites

Use two isolated Discourse development installs at the implementation revision. Give them separate PostgreSQL databases, Redis namespaces, file stores and hostnames. Configure verified TLS for both through trusted local development certificates or staging ingress. Ensure each peer can reach the other and has a working mail sink for account challenges. If the addresses are private, approve only the test origins and address ranges on each link. Start the development services from each checkout.

```sh
bundle install
pnpm install
bin/rake db:migrate
bin/dev
```

Seed one admin, one non-admin category group moderator and one ordinary reader on each site. Allow group moderation, enable Community Links, and create public and restricted category trees with different group audiences. Seed a closed topic, posts in a descendant, a hidden reply and a topic with a file. Use accounts with the same verified primary email and accounts with different verified addresses.

## Automated checks

Run the planned plugin suites from the repository root.

```sh
bin/rspec plugins/discourse-community-links/spec
bin/qunit --filter "Community Links"
```

Include request and service tests for peer authorization, private destination approval and per-hop redirect validation, concurrent link limit consumption, ordering and deduplication, media caps and secure uploads, and control/apply races. Use controlled time for seven-day expiry, the 24-hour rotation overlap, the 30-day inbox window and retry schedules.

## Two-site scenarios

| Exercise | Expected outcome |
|---|---|
| Preview and confirm an invitation, retry confirmation, replay a used token in a different session and try one past expiry. Attempt admin actions as a regular user. Rotate and send with the old key before and after expiry. | The intended pair activates once. Restricted attempts fail. Both peers continue exchanging authorized changes after rotation. |
| Offer one category and leave another undisclosed. Propose and accept a bridge as category group moderators. Repeat with two-way, send-only and receive-only bridges. Post during backfill and in a new descendant. | Discovery lists only offered categories. Both managers see effective scope and audience. Closed topics backfill, live changes catch up once in the enabled direction, and new descendants appear on first use. |
| Reply on both sites while peer traffic is interrupted. Inject duplicate and out-of-order deliveries, including a delayed parent. Move a shared topic outside the tree and into an overlapping tree, then return it. Restrict the audience mid-stream. | Copies converge on eligible order and reply relationships. Local permalinks remain stable, the original bridge is retained, the unrelated category stays private, and audience drift suspends sharing. |
| Verify one matching account and leave a second unmatched. Attempt pairing with different verified addresses and revoke a successful pair. | Native attribution, notifications and profile information match local preferences and permissions. The unmatched or revoked pairing uses a staged author on subsequent deliveries. |
| Close, pin, unlist, archive, move, delete and recover through native UI. Hide a shared post and race flag resolutions. Revoke the partner moderator's grant while a command is queued. | Authorized actions converge in enabled directions. Hidden content is suppressed. One terminal resolution settles both queues. Revoked actions fail and no new general privileges appear. |
| Mirror a secure attachment and disconnect its source. Try oversized media, a redirect to an unapproved host and an edit introducing local media. | Authorized readers can still access the local copy. Media failures leave the post available. Disallowed destinations are never fetched or previewed, and the authorized edit uses the same import rules. |
| Pause, queue changes and resume within seven days. Repeat across expiry. Unlink with pending work and the peer offline, then reconnect. Inspect Activity and staff records on both sites. | Replay is ordered and idempotent. Expiry is visible. No delivery applies after local removal or after peer acknowledgment of removal. Retained copies and local media remain available subject to local permissions with a dated notice. History omits credentials and personal data. |

## Pilot measurements

Drive 20 unique eligible deliveries per second per site after warm-up. Measure committed sender change to receiver visibility using synchronized clocks. Report the share within ten seconds for text and moderation separately from media. Record first-attempt proposal or acceptance by managers without admin help, and test successfully imported pilot files after disconnecting the source. Use the launch cohort and adoption, cross-site reply and support-ticket definitions in [the specification](spec.md).
