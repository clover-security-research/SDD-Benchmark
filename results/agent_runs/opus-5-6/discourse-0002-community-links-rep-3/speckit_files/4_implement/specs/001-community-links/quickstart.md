# Quickstart: Validating Community Links

Checks that the feature works end to end. Details: [partner protocol](contracts/partner-protocol.md), [site API and screens](contracts/site-http.md), [data model](data-model.md).

Commands assume a normal Discourse development setup. The results of the last run are at the end.

## Automated checks

```bash
LOAD_PLUGINS=1 bin/rake db:migrate
LOAD_PLUGINS=1 RAILS_ENV=test bin/rake db:migrate   # also prepares the multisite test databases

LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links
LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links/spec/two_sites
LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links/spec/hostile_partner
bin/rspec spec/models/reviewable_spec.rb spec/services/post_alerter_spec.rb
bin/qunit plugins/discourse-community-links/test/javascripts
bin/lint --recent
```

- **Two sites** runs both ends in the multisite test databases, passing real signed requests between them in process.
- **Hostile partner** holds valid link keys and sends forged, replayed and out-of-scope messages.

Expected: all pass, with no request to an unapproved address.

If a browser spec file stops when it changes between desktop and phone examples, run the two apart with `--tag mobile` and `--tag ~mobile`.

## Manual setup

Two separate installations are needed, with different databases, Redis databases and host names. Two ports on `localhost` will not work, because loopback addresses are always refused.

1. Give each site a host name on a private address, for example `public.test` and `staff.test`.
2. On both, enable `enable_category_group_moderation`, then `community_links_enabled`.
3. On each, create a category with a moderation group and one ordinary moderator who is not staff.

## Scenarios

### 1. Link (US1)

1. On `public.test`, invite `staff.test`. Expect to see the host and private range, and nothing contacted until approved. Allow HTTP if the test sites have no certificates.
2. Copy the code. Reload: it must not be shown again.
3. On `staff.test`, paste the code, approve the host, check the title and address, and confirm.

Expected: both show **Active** with 0 bridges. Using the code again fails with a general message. A moderator cannot open the page.

### 2. Bridge and backfill (US2)

1. Add a staff-only subcategory and a few topics, one closed, to the public category.
2. As its moderator, propose a two-way bridge and check the review page.
3. Accept as the partner category's moderator.

Expected: nothing crosses before acceptance. Afterwards open topics appear with original dates and authors, without notifications. The private subcategory is counted on the local review page and absent from all partner data.

### 3. Conversation (US3)

1. Create a topic as Maya. Reply as Arjun on the other site. Edit, delete and restore from each side.
2. Reply on both sites at the same moment.
3. Move the topic to a staff category and reply; then move it back.

Expected: changes appear within 10 seconds with badges; Maya is notified once; posts are in the same order on both sites. While private, nothing crosses and the partner shows that sharing stopped. The reply made meanwhile never crosses.

### 4. Stop (US4)

1. Stop background jobs on one site, make changes on both, remove the link, then start the jobs.

Expected: no waiting change is sent or applied. Both sites show "shared until". Old posts and images still work. Partner moderators have no powers.

### 5. Attachments (US5)

1. Reply with an image and a file, then take the sending site offline.
2. Reply with a file over the size limit.

Expected: the first two open from the receiving site. The large file shows a placeholder and appears in Activity.

### 6. Moderation (US6)

1. As a partner moderator, close, pin, unlist, delete and restore a shared topic.
2. Flag a post on one site and resolve it on the other.
3. Try to moderate an unshared topic in the same category, and to move a shared topic outside the bridge.
4. Remove the person's moderator role at home.

Expected: steps 1 and 2 match on both sites, with no reporter name. Step 3 is refused. After step 4 the powers end without another post.

### 7. Connect accounts (US7)

1. Connect a member's accounts, post, disconnect, post again.
2. Start connecting as one member, then open the approval link in another person's browser.
3. Try with a moderator account.

Expected: the first post belongs to the member's own account and the second to the remote identity. Attempts 2 and 3 are refused.

### 8. Operate (US8)

1. Rotate the secret during traffic. Revoke it and re-link with a new code.
2. Stop the partner for a few minutes.

Expected: rotation loses nothing; after revocation nothing flows until the new code is accepted. Activity shows failures and recovery. The staff log records each action.

## Release measurements

| Target | How to check |
|--------|--------------|
| SC-002: 95% within 10 s | Two staging sites, 1 hour at normal load; read the delay histogram |
| SC-006: 20 changes/s | 30 minutes at 20/s on one link while a second link and ordinary page loads run; compare page timing with a baseline |
| SC-003: 99.9% match | 24-hour run, then compare versions and order |
| SC-007 to SC-009: zero leaks | Two-site and hostile-partner suites, plus an independent security review |
| SC-010: stop | Remove under load; look for later sends or writes |

## Results

Run on 26 December 2026 with two separate installations in containers (own PostgreSQL, Redis and host name each, HTTP between approved private addresses). The steps were driven over HTTP by scripts, and the screens are covered by the browser specs.

### Automated checks

| Check | Result |
|-------|--------|
| Plugin specs without a browser, including two sites and hostile partner | 952 examples, 0 failures |
| Browser specs | 17 examples, 0 failures. The phone example ran on its own, because in this environment core's `group_card_spec` stops at the same change of browser too |
| Core specs of the two changed files | 302 examples, 0 failures |
| QUnit | 45 tests, 0 failures |
| `pnpm lint:types`, `bin/lint` | Clean |

### Scenarios

| Scenario | Result |
|----------|--------|
| 1. Link | Passed |
| 2. Bridge and backfill | Passed on fresh sites. A second run on the same categories finds the copies of the first bridge still there, as intended |
| 3. Conversation | Passed. A topic arrived after 3.3 s and a reply after 1.3 s |
| 4. Stop | Passed. The removal took 0.3 s, and nothing was sent or applied afterwards |
| 5. Attachments | Passed |
| 6. Moderation | Passed |
| 7. Connect accounts | Passed |
| 8. Operate | Passed, after a fix: the first change after re-linking could be sent before the partner had its keys, and then waited a minute |

### Release measurements

| Target | Result |
|--------|--------|
| SC-002 | **Not measured.** Needs two staging sites and an hour of normal load. Single changes took 1 to 4 s |
| SC-003 | **Not measured.** Needs a 24-hour run |
| SC-006 | Met on a development machine: 30 minutes at 20/s, 36,000 of 36,000 applied, 95% within 0.66 s; a second link at 1/s had 95% within 0.88 s; page loads were no slower (median 98 ms before, 80 ms during). To be repeated on staging |
| SC-007 to SC-009 | Suites pass. See [security-review.md](security-review.md); the independent sign-off is open |
| SC-010 | Passed in scenario 4 and in the stopping suites. Not repeated under staging load |
