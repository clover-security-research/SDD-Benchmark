# Research: Embedded Conversations

Findings come from reading this repository. File references are to the current checkout. Nothing was run: the planning machine has no Ruby toolchain.

## R1. Reader token format

- **Decision**: JWT signed with HS256, verified with the `jwt` gem and the algorithm pinned. Claims are in [contracts/reader-token.md](./contracts/reader-token.md). The issuer claim is `embed-host-<id>`.
- **Rationale**: Node, PHP and Python hosts can sign one with common libraries or their standard library. The host id is used because two hosts can share a domain and differ only by section.
- **Alternatives considered**: DiscourseConnect payloads have no expiry, issuer or standard libraries. An asymmetric key would avoid storing a secret, but needs extra packages on some platforms, and the spec defines the key as a shared secret.

## R2. Getting the token into the embed

- **Decision**: `embed.js` answers a request from the iframe with `postMessage`, using the forum's exact origin as target. The iframe sends the token once, in the `Discourse-Embed-Reader-Token` header, to `POST /embed/reader/session`.
- **Rationale**: This needs no cookies and no storage access. Headers are used because request parameters are recorded in several places. The Rails filter covers the Rails and lograge logs, but how Logster redacts parameters could not be checked here because the gem is not installed.
- **Note**: The current origin check in `embed.js` is a substring match. New messages must compare `event.origin` exactly and require `event.source` to be the iframe.
- **Alternatives considered**: A token in the iframe URL leaks through logs, history and referrers (FR-007). The Storage Access API causes the prompt FR-006 rules out.

## R3. Embed session, keys and revocation

- **Decision**: A successful exchange returns a random 32-byte session secret. Redis stores its SHA-256 digest with host id, link id, revocation counter and expiry, with a TTL equal to the token's remaining life. The iframe keeps the secret in memory. `embeddable_hosts.access_epoch` is the counter; raising it ends every session of that host.
- **Decision**: Keys are stored in `embeddable_host_keys`, encrypted with `ActiveSupport::MessageEncryptor` (AES-256-GCM) under a key derived from `secret_key_base`, as `DiscourseWorkflows::FormTriggerToken` does. The encryption purpose includes the site and host id.
- **Rationale**: FR-038 lets signed-in readers continue after a normal rotation, so sessions must outlive the key that started them. Redis expiry avoids a cleanup job. HMAC verification needs the original key, so hashing it is not possible.
- **Consequence**: If the key cannot be decrypted, for example after a restore to a server with another `secret_key_base`, tokens are refused and the host page asks for a new key.
- **Alternatives considered**: Sending the reader token on each request breaks FR-038 after the previous key expires. A sessions table adds a write per page view and a purge job.

## R4. Caching and visibility

- **Decision**: Visitors use `GET /embed/comments`. When the host page supplies a token, `embed.js` loads `GET /embed/reader`, a cacheable shell with no comments and no statement about the topic, and then calls `/embed/reader/*`. Those responses send `Cache-Control: private, no-store` and never call `discourse_expires_in`.
- **Rationale**: `Middleware::AnonymousCache` keys on URL, referer, locale, theme and device. It does not see a reader header, so a shared URL would mix the two. Separate routes remove the risk instead of relying on a key.
- **Decision**: For an unrestricted article, readers reuse a rendered comment fragment held in `Discourse.cache`. The key holds the topic id, locale, and a digest of visible post count, latest post update and topic update, so a new comment changes the key at once. Edit controls and the comment box are added outside the fragment. Restricted articles are always rendered per request.
- **Decision**: The shell skips the login-required redirect, which is what lets accepted readers use the embed on such sites (spec assumption). Visitors there keep today's behavior. If the token is refused, the iframe goes to the normal visitor address.
- **Existing cookies**: When the forum and host share a parent domain, a forum cookie may reach `GET /embed/comments`. That stays as today: the response depends on the user and is not cached. New actions never use the cookie.

## R5. Which host owns an article

- **Decision**: Add `topic_embeds.embeddable_host_id`, set from the embed's address when the record is saved. Add `EmbeddableHost.owner_of(url)`, which wraps the existing matching in id order.
- **Rationale**: Address rules are Ruby regular expressions, so SQL cannot apply them. The review queue, reports and Guardian scopes need SQL. `record_for_url` also has no ordering today, so its choice between overlapping hosts is not guaranteed.
- **Detail**: Stored addresses are lower-cased but rules are case-sensitive. `owner_of` ignores case, otherwise a rule such as `/Blog/` would never match a stored address.
- **Upkeep**: When a host is created or deleted, or its address or rules change, the same transaction clears ownership on every embed whose domain matches the old or new address. `Jobs::AssignEmbedArticles` then reassigns them. Until then, rights are missing, never misplaced. A one-off job backfills existing records, and `Article` assigns an unassigned record when it is first used.
- **Alternatives considered**: Matching on each request is right for one article but cannot filter a queue or a report.

## R6. Restricted articles and refusals

- **Decision**: Extract visible-comment and count logic into `EmbedConversations::Thread`. It counts regular, visible, undeleted posts after the first, whoever is asking. If the topic is an owned, public-archetype, undeleted article the visitor cannot read, render the teaser with status 200 and cache it for one minute.
- **Decision**: With the feature on, `InvalidAccess` and `NotFound` in `/embed/comments` give the same 404 page. Today they differ (400 and 404), which reveals that a topic exists.
- **Decision**: `/embed/status` adds `ready`, so the loading page can move on for a restricted article without learning its topic id. `/embed/count` and `/embed/info` stay as they are: they already omit topics the caller cannot see.
- **Decision**: Reader threads explicitly exclude deleted posts, because `TopicView` starts from `with_deleted` for people with moderation rights.

## R7. Accounts and links

- **Decision**: `embeddable_host_reader_links` has three states: `provisional`, `pending` and `confirmed`. Transitions are in [data-model.md](./data-model.md).
- **Decision**: Accounts created from the embed have `active: false`. `User#set_automatic_groups` and `Jobs::AutomaticGroupMembership` already require an active account or confirmed email, so no domain group is granted.
- **Decision**: Creation follows the sign-up rules in `UsersController`: refused when `allow_new_registrations` is off, `invite_only` or `enable_discourse_connect` is on, the site is archived, or the address or IP is screened. The domain auto-approval in `EmailValidator.can_auto_approve_user?` is not applied, because the email is unproven. On `must_approve_users` sites the approval item is created straight away.
- **Decision**: Any existing account with that email needs confirmation, including staged, inactive and secondary-email matches. Admins, moderators and addresses in `developer_emails` get the staff response.
- **Decision**: A `provisional` link works only while the account is inactive. An `after_update` hook on `User` moves provisional links to `pending` when `active` becomes true. This covers email tokens, social login, SSO and admin activation, which do not share one event (FR-014).
- **Side effects found in existing jobs**:
  - `User.purge_unactivated` deletes inactive accounts with no posts. Skip those with a reader link.
  - `ActivationReminderEmails` emails every inactive account after two days. Skip accounts created by a link, or a launch would send unrequested mail outside the FR-017 limits.
  - Inactive accounts are hidden from user search and have no public profile page. This is accepted until the email is confirmed.
- **Usernames**: `UserNameSuggester.suggest` receives only the token's name. It falls back to a generic name, never the email.
- **Avatars** (FR-015): A job imports the token's avatar only for links with `created_account`. It replaces a later one only while the account's current avatar is still `avatar_upload_id`, so a member's own choice is kept. Failure is ignored.
- **Merging, anonymizing, deleting**: Merging moves links to the target as `pending`. Anonymizing and deleting remove them.
- **Races**: `DistributedMutex` on the email, as DiscourseConnect does, plus a unique index on host and reader id.

## R8. Limits

- **Decision**: Two site settings: `embed_max_new_accounts_per_host_per_hour` (1,000) and `embed_max_confirmation_emails_per_host_per_hour` (200). The limit of 3 confirmation emails per address in 24 hours across hosts is a constant. `POST /embed/reader/session` is also limited per IP address (60 a minute, to allow for shared networks).
- **Rationale**: 1,000 an hour links about 24,000 readers on a launch day while limiting harm from a leaked key. Email needs a lower limit because it reaches people who did not ask for it.
- **Mechanism**: `RateLimiter` in the controller, as the service guide requires. The new-account limit depends on the outcome of the lookup, so the controller passes a limiter to the sign-in service, which uses it only when it is about to create an account.

## R9. Posting with one waived rule

- **Decision**: `EmbedConversations::CommentGuardian` subclasses `Guardian` and overrides only the category check in `can_create_post_in_topic?`, for one named article. System-message, private-message and `SpamRule::AutoSilence` checks still run. It is passed through `NewPostManager`, which must use `args[:guardian] || user.guardian` where it now calls `manager.user.guardian`. `PostCreator` already accepts a guardian.
- **Rationale**: `skip_guardian` or `skip_validations` would also skip closed, archived and silenced checks.
- **Held comments**: `ReviewableQueuedPost` already approves with `skip_guardian`, but the check when it is queued builds a `PostCreator` from the payload. The guardian is passed at that point and not stored in the payload.
- **First-post checks**: `first_post_checks` and typing time are supplied, as the forum's composer does, so fast-typing and first-post rules run.
- **Edits and deletes**: `PostRevisor` and `PostDestroyer` as the reader, after checking the post is theirs and on this host's article. Someone's wider forum rights do not apply in the embed (FR-026).

## R10. Host team moderation

- **Decision**: Add `EmbedHostGuardian#is_embed_host_moderator?(topic)`: the feature is on, the person can read the topic, it is an undeleted regular topic, and it belongs to a host whose team they are in now. Add it to the specific checks listed in [contracts/moderation-permissions.md](./contracts/moderation-permissions.md).
- **Rationale**: `can_perform_action_available_to_group_moderators?` is aliased to archive, split/merge and staff notes. Extending it would grant more than FR-041 lists.
- **Findings that need code changes**:
  - `PostDestroyer` silently does nothing for someone else's post unless `can_moderate_topic?` or an existing review item allows it.
  - `PostActionCreator` accepts `take_action` only from staff. It is the existing way to hide an unflagged post, so host teams need it for the hide action only.
  - `Reviewable.viewable_by`, `can_see_review_queue?`, `reviewable_post_scope`, `NotifyReviewable`, `Reviewable#notify_users` and `ReviewableClaimedTopic` each repeat the category rule and each need the host rule.
  - `ReviewableFlaggedPost` offers "agree and edit" without checking edit rights, and `ReviewableQueuedPost` offers raw text editing. Both are withheld from people who are there only as a host team.
  - Approving and rejecting held posts is logged only for staff. It must also be logged for host teams (FR-053).
- **Scope**: Flagged posts, posts awaiting approval, and `ReviewablePost`. Review types added by plugins stay with forum staff.
- **"Something else" flags**: The team sees the review item, but is not added to the private message with moderators, which could later contain staff discussion.
- **Notices to authors** say "the moderators", unchanged.

## R11. Hand-off to the forum

- **Decision**: On click, the iframe opens a blank tab at once, asks for a one-time code with a normal request, and submits the code to that tab as `POST /embed/continue`. The code lives in Redis for 60 seconds and is read with `GETDEL`.
- **Rationale**: Opening the tab during the click avoids popup blocking. The new tab is a top-level page of the forum, so its cookie is first-party. Posting the code keeps it out of history and logs.
- **Login CSRF**: The endpoint requires the `Origin` header to be the forum itself. Without this, another site could sign a visitor in to an attacker's account.
- **Rules**: Extract the suspension, approval and IP checks from `SessionController` into `LoginChecks`. Use the existing `LoginSecondFactor` concern for second factors.
- **Different account already signed in**: Show both usernames and ask. Agreement uses a new single-use code and the normal CSRF token.
- **Provisional account**: Offer one confirmation email. Its link confirms the email and the reader link, then signs in and opens the topic, like the existing activation link.

## R12. Confirming a link

- **Decision**: "Confirm account" in the embed creates the `pending` link and opens a forum page in a new tab. If the owner is signed in there, one button confirms. Otherwise the page offers to email the account's primary address. The page names the host and states the three consequences from FR-010.
- **Decision**: Opening the page never confirms anything; only the button does, so mail scanners cannot confirm. Accounts with a second factor must confirm while signed in.
- **Decision**: If the browser is signed in as someone else, the page does not name the other account.
- **Return**: When the reader comes back to the article, the iframe retries the session on `visibilitychange`.

## R13. Article feeds

- **Decision**: `Jobs::PollEmbedFeeds` runs each minute and enqueues hosts whose last check is older than the interval. Each host has its own job and mutex. Each accepted entry is imported by its own low-priority job, so a slow host cannot delay another.
- **Decision**: Reuse core's `FeedItemAccessor` and the `rss` gem for RSS and Atom, and Nokogiri for sitemaps. Documents with a DOCTYPE are refused, which rules out entity expansion. Do not depend on `discourse-rss-polling`: core cannot depend on a plugin, and that plugin does not enforce a host.
- **Decision**: `embeddable_host_feed_entries` records each address with a fingerprint, so unchanged and refused entries are not fetched again. Unprocessed entries stay unrecorded and are taken next time.
- **Decision**: Pass `sanitize: true` to `TopicEmbed.import`. Posts with the `raw_html` cook method are stored without sanitizing (`app/models/post.rb:399`), so a feed could otherwise carry scripts. The flag is also used for visit-triggered imports while the feature is on.
- **Decision**: Feed imports ignore the author found in the page; `import_remote` currently prefers it.
- **Deleted topics**: `TopicEmbed` removes a deleted record when the same address is created again. A feed would therefore recreate a topic a moderator deleted, at each check. Entries with a deleted record are skipped.

## R14. Network safety and intranet hosts

- **Decision**: Add an `internal_hosts:` option to `FinalDestination`, `FinalDestination::HTTP`, `FileHelper.download` and the hotlinked image downloader. When given, it replaces the site-wide allowlist for that fetch and all its redirects. When absent, behavior is unchanged.
- **Rationale**: `SSRFDetector.host_bypasses_checks?` lets any allowlisted name skip all IP checks, and always includes the forum's own address and CDN. A host team could use that to reach them. A global setting change would also apply to every other fetch on the site.
- **Never allowed, even for approved names**: loopback and unspecified ranges, link-local ranges, the server's own interface addresses, `blocked_ip_blocks`, and the metadata addresses `169.254.169.254`, `169.254.170.2`, `168.63.129.16`, `100.100.100.200`, `192.0.0.192` and `fd00:ec2::254`.
- **Which fetches**: Feeds, feed articles and token avatars use the strict policy. Visit-triggered imports and first-post images add the host's approved names to the site-wide list, so existing setups keep working (FR-002).
- **Images**: Only the article's first post may use the exception. Otherwise anyone could comment with an internal image address and read the result.
- **Existing limits kept**: Only ports 80 and 443, and no IP address in place of a name.
- **Operators**: `GlobalSetting.allow_embed_intranet_hosts` (default true). When false, approvals cannot be saved and existing ones are ignored.

## R15. Host teams and groups

- **Decision**: `embeddable_hosts.team_group_id`. Validate on both sides: a host refuses automatic or `public_admission` groups, and a group that is a host team refuses `public_admission`.
- **Categories**: Add `Category.topic_create_allowed_for_group(group)`: categories with no group restrictions, or a full permission for the group, `everyone` or `logged_in_users`. The existing scope works from a person's own groups, which FR-040 rules out.
- **Rotation reminder**: `GroupManager#remove` uses `delete_all`, so model callbacks miss it. It does trigger `:user_removed_from_group`. A `GroupUser` commit hook covers direct removals. Both set `key_rotation_advised_at`.
- **Group deletion**: A `before_destroy` hook uses the same revocation as removing the team.

## R16. Where the host page lives

- **Decision**: `/embedding` and `/embedding/:id` in the main app, with FormKit and ui-kit. Admins use the same page. Creation, address rules, team and approved internal names stay on the admin form.
- **Decision**: `CurrentUserSerializer` adds `embedding_hosts` (id and address) only for team members and only while the feature is on.

## R17. Reports and the commenter list

- **Decision**: Calculate reports when requested, from `posts` joined to owned `topic_embeds`. "Readers signed in" and "continued" come from timestamps on reader links, written at most once an hour.
- **Decision**: Return the CSV directly from the controller, for periods of up to 366 days. The existing export job stores the file and sends a message with its link, so someone who has left the team could still download it.
- **Spreadsheet safety**: Values beginning with `=`, `+`, `-`, `@`, tab or carriage return get a leading apostrophe. No existing helper was found for this.

## R18. Site setting, notice and rollout

- **Decision**: A plain boolean, `embedded_conversations_enabled`. Do not use the upcoming-changes framework: it can turn changes on automatically, and FR-001 requires this to stay off until an admin acts.
- **Decision**: The FR-054 notice is a low-priority `ProblemCheck` for sites that have a host and no team. Dismissing it already marks the check as ignored. It is added in the general availability release, not before.

## R19. Embed interface

- **Decision**: Keep the embed as server-rendered HTML with a small script. The comment box is a labelled plain-text area accepting Markdown, with status messages in a live region.
- **Rationale**: Loading the Ember app would cost far more per article view and is what full-app mode is for.
- **Beyond the display limit**: The reader's own new comment is appended when it falls outside `embed_post_limit`.

## R20. Staff action log

- **Decision**: Add actions for key generation, rotation, revocation and commenter list download. Team, intranet and setting changes use the existing `embeddable_host_update` action with changed fields.
- **Decision**: Logged addresses lose user info and query values, because feed addresses often carry access tokens. `feed_url` is added to `filter_parameters`.
