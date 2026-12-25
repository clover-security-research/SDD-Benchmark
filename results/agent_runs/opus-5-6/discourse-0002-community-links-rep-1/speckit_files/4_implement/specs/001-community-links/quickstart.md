# Quickstart: Validating Community Links

Formats are in [contracts](./contracts/); fields are in [data-model.md](./data-model.md).

## Automated checks

```bash
LOAD_PLUGINS=1 bin/rake db:migrate
LOAD_PLUGINS=1 RAILS_ENV=test bin/rake db:migrate
LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links/spec
bin/rspec spec/lib/final_destination
bin/qunit plugins/discourse-community-links/test/javascripts
bin/lint --fix --recent
```

Expected: all pass. The two-site specs run both sides in one process using the multisite test databases. The hostile partner specs send correctly signed but forbidden deliveries.

## Two local sites

Loopback addresses are always refused, so `localhost` cannot be linked. Use names that resolve to the machine's private network address, which also exercises host approval.

```bash
# /etc/hosts, with your own LAN or bridge address
192.168.1.20  site-a.test site-b.test
```

Run the app twice from separate checkouts, each with its own database, Redis database and port:

| Variable | Site A | Site B |
|---|---|---|
| `DISCOURSE_DEV_DB` | `discourse_a` | `discourse_b` |
| `DISCOURSE_REDIS_DB` | 1 | 2 |
| `DISCOURSE_HOSTNAME` | `site-a.test` | `site-b.test` |
| `UNICORN_PORT` | 3000 | 3001 |

Set `UNICORN_BIND_ALL=1` for both so they listen on the network interface, and run Sidekiq for each. On both, enable `enable_category_group_moderation` and then `community_links_enabled`. Create an admin, a category moderator and a member on each.

## Scenarios

| # | Do | Expect |
|---|---|---|
| 1 | Invite B from A, paste the code on B | B lists the private host and range and contacts nothing until approved. After approval of the host with unencrypted access on both sites, and confirmation, both show the link as active. The code fails if used again |
| 2 | Propose a two-way bridge on A as category moderator; accept on B | Nothing crosses before acceptance. Then up to 30 recent open topics appear on each side with original dates and no notifications |
| 3 | Post on A, reply on B, edit on A | Each appears within 10 seconds with a "via" badge. The author on A gets a reply notification |
| 4 | Move the topic to an equally open category, then to a staff category | Replies keep crossing after the first move. After the second they stop, both sites show "no longer shared" and B does not learn where it went |
| 5 | Post a whisper, a hidden post and a post in a narrower subcategory | None reaches B |
| 6 | Attach an image and a file on A, then stop A | Both still open on B |
| 7 | As B's moderator, close the mirrored topic; flag a post on A and resolve it on B | The topic closes on A, credited to that moderator. The flag resolves on both |
| 8 | Send B a signed delivery for a topic that was never mirrored | Rejected with `unknown_reference`; the topic is unchanged |
| 9 | Connect two accounts with the same email, confirming on each site | Old and new mirrored posts belong to the local account. Without the second confirmation they stay with the shadow account |
| 10 | Pause, post, resume | Nothing crosses while paused; changes then arrive in order |
| 11 | Rotate the secret, then revoke | Traffic continues after rotation. Revoking stops it until a new code is exchanged |
| 12 | Queue changes on both sites, then remove the link on A | Nothing more is sent or applied on A once removal is confirmed. Topics on both sites show who they were shared with and until when |
| 13 | Turn `community_links_enabled` off, then on | All endpoints return 404 while off. Links, bridges and content remain |

Before beta, repeat 1, 3, 6 and 12 between two HTTPS sites, and measure delay at 20 changes a second for 10 minutes: 95% within 10 seconds and 99% within 60 (SC-002).

## Results

Recorded on 2026-12-25.

**Setup**: two production-mode sites, `site-a.test` and `site-b.test`, over HTTPS with a local certificate authority. Both ran in one container on a shared 192-core machine that was busy with other work (load average 75 to 180), each with its own database, Redis databases and 6 Sidekiq processes. There was no real network distance between them, so add the round trip of a real connection to the figures.

**Delay at 20 changes a second for 10 minutes** (`script/load_test.rb`, 12,000 replies in 40 topics, measured from the change to its application on the partner):

| Measure | Result | Target |
|---|---|---|
| 50% within | 0.34 s | |
| 95% within | 0.96 s | 10 s, met |
| 99% within | 1.83 s | 60 s, met |
| Slowest | 3.37 s | |
| Failed or refused | 0 of 12,056 deliveries | |

**Scenarios**: 1 to 7 and 9 to 13 were run through the sites' HTTP interfaces and behaved as expected. Unencrypted access in scenario 1 could not be exercised because both sites used HTTPS; specs cover it. Scenario 8 is covered by the hostile partner specs, which send correctly signed deliveries.

One difference was found and fixed: after a revoked link was restored, changes that had already been tried kept their old retry time, which can grow to 6 hours. They are now due as soon as trust is restored, and arrived 18 seconds after it (72 seconds before the fix). The load figures were measured just before this fix, which only touches the handshake.

**Screens**: checked in light and dark modes and at mobile width for overflow, and by keyboard order, accessible names and axe-core. No real screen reader was used, so that check is still open before beta.
