# Validate moderation appeals

Run these scenarios after implementation in a disposable Discourse development/test site with PostgreSQL, Redis, installed Ruby/JS dependencies, a working job worker and a development mail inbox. Use the repository's normal browser/system-test setup for passkey and social-login fixtures. This guide describes acceptance of the planned behavior.

## Start and run checks

From the repository root, prepare the test database and exercise existing integration anchors:

```sh
RAILS_ENV=test bin/rails db:prepare
bin/rspec spec/requests/dsa_notices_controller_spec.rb spec/requests/dsa_statements_controller_spec.rb spec/system/review_dsa_moderation_spec.rb spec/system/dsa_notice_spec.rb
```

Run the feature suites against a disposable, seeded test database:

```sh
bin/rspec spec/requests/dsa* spec/models/dsa* spec/lib/dsa* \
  spec/services/dsa/{concurrent_appeal,apply_appeal_outcome}_spec.rb \
  spec/jobs/{dsa_appeal_digest,deliver_appeal_outcome,prompt_dsa_appeals_enablement}_spec.rb \
  spec/mailers/dsa_appeal* spec/system/{dsa_appeal_invitation,dsa_appeals}_spec.rb
bin/rspec spec/requests/{session_controller,omniauth_callbacks_controller}_spec.rb spec/lib/auth/default_current_user_provider_spec.rb
LOAD_PLUGINS=1 bin/rspec plugins/chat/spec/models/chat/reviewable_chat_message_spec.rb
bin/qunit --filter "Moderation appeals"
```

For interactive checks use the running development site, run pending development migrations with `bin/rails db:migrate`, and enable DSA reporting followed by appeals in admin settings. Create an affected member, two moderators of a test category, an independent global moderator, a linked accountless notice address and a separate representative address. Enable category routing. Retain captured mail and use separate browser profiles for each identity.

| Exercise | Expected observation |
| --- | --- |
| Have one moderator record two eligible measures concerning one member, including a suspension from a flagged category post. Open the suspension mail. Repeat with password, social login, passkey and email-code fixtures. | Each method reaches My appeals with separate references and deadlines. Unrelated HTML redirects there, unrelated JSON and writes are denied. Case requests, drafts, scoped notifications, private files and live changes work. Sign-out terminates access. Test loss of eligibility while suspended and restoration on suspension expiry. |
| File on one decision with a screenshot and topic URL. Edit/remove the first post afterward. Try a private link, 49/50 and 20,000/20,001 characters, and 10/11 items, including on replies. Quote a shared reply, reload a draft, then submit. | Second decision stays unappealed. Valid boundaries succeed, invalid submissions identify the field and retain drafts. Snapshot is unchanged on both sides; restricted evidence exposes no title or identity. No unrelated upload or draft can be read. |
| Close a notice with No action from its staff message. In a signed-out browser open the emailed reference and verify the six-digit code. Return just before and at the 30-day expiry. Forward the private invitation to a second address. | Notice receipt differs from decision reference. Submitter sees the correct content and can file. Expired access requires verification. Verified representative joins the same thread. A visitor with only the register reference and an unrelated verified email gets no private data or file. Multiple replies within an hour produce at most one digest per accountless party. |
| Try to claim and confirm as original actor, another category reviewer, an unrelated reviewer and an admin. Remove eligible local reviewers, then empty the fallback group. Restore an independent reviewer with adequate authority and confirm a reason. | Only authorized independent reviewers can decide. Routing follows the origin category, then fallback, then flags reassignment with the case open. Staff notes respect original visibility. The party sees only team attribution, including in mail and HTML. |
| Run each supported outcome in the [matrix](contracts/interfaces.md). Freeze time at and just after deadline. Race two filings and two confirmations; interrupt an effect after commit, retry it, and simulate failure through 24 hours. Add a later independent restriction before application. | At deadline initial filing works; after it only a filed case proceeds. One case/outcome/effect and one outcome notice per party. Shortening updates the end time and expiry job. No action overturn attaches the appeal to review. Later restrictions survive. Persistent failures stay visible to staff without a false applied label. |
| Backfill twice while recording another statement, including an old decision, missing original content, and a year boundary. Compare year/outcome register filters with CSV. Download a party file and open admin metrics. | Stable unique year sequences, original deadlines, unavailable historical content, one public row per decision. CSV and register agree across pages. HTML contains shared chronology then thread. Only admins export; no staff or private details leak. For one overturn, one modify and one uphold the overturn percentage is one third. |
| Disable public register, then disable appeals; exercise a chat decision and an eligible legacy-email site at GA. | Register closes, admin reporting remains available while appeals are enabled. Disabled and chat flows retain configured email instructions. Eligible admins receive the enablement prompt. |

Partner validation records median filing duration, percentage decided in 14 days for mature cohorts, and the 60-day before/after legacy email counts. Record whether each of the three party types could retrieve an outcome independently and whether every trial applied the specified effect with team attribution.

## Local validation record

On December 23, 2026, the PostgreSQL and Redis test site exercised member filing, private uploads, independent review, representative verification, delivery and the effect matrix. Browser trials covered password and email-code access while suspended. Request trials used the existing passkey and social-provider fixtures. The simultaneous-filing and confirmation trial used separate PostgreSQL connections.

In two disposable site databases, the backfill ran twice across a year boundary. Each database assigned two references and two deadlines for two decisions. Both reruns preserved the references and deadlines. Both decisions in each trial lacked historical actor and content evidence, and the coverage report counted both fields as unavailable.

## Partner validation record

The February 8, 2027 beta and April 6, 2027 general availability dates are rollout targets. Partner observations are pending. Record the enablement date and weekly feedback for each participating site here as they become available.

| Criterion | Required partner observation | Result |
| --- | --- | --- |
| SC-001 | Median elapsed days from filing to decision, with the filing cohort and number decided. Target below 5 days. | Pending |
| SC-002 | Filings decided within 14 days divided by all filings in the mature cohort, including unresolved cases. Target at least 90%. | Pending |
| SC-003 | Counts of appeal emails in the 60 days immediately preceding enablement and the first full 60 days afterward. Record both date ranges and the percentage reduction. Target at least 80%. | Pending |
| SC-004 | Suspended member, accountless submitter and invited representative each identify the decision, submit evidence and retrieve the reason. | Pending |
| SC-005 | For each supported measure, record the selected outcome, actual effect, party-visible team attribution and exclusion of the original moderator. | Pending |
