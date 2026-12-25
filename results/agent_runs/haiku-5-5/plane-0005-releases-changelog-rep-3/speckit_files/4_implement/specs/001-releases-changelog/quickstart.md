# Quickstart: Validating Releases & Public Changelog

**Feature**: `specs/001-releases-changelog/spec.md` | **Contracts**: [workspace-api](./contracts/workspace-api.md), [public-api](./contracts/public-api.md), [widget-api](./contracts/widget-api.md) | **Data**: [data-model.md](./data-model.md)

This guide proves the feature works end to end on a local stack. It lists setup, run commands and the expected result for each user story. It does not repeat implementation code; see `tasks.md` (created by `/speckit-tasks`) for build steps.

## Prerequisites

- Docker and Docker Compose.
- Node and pnpm matching the repo (`pnpm` workspace).
- `uv` at the version pinned in `apps/api/pyproject.toml` (`required-version`).
- Repo setup: `./setup.sh` (generates `apps/api/.env`).
- A test mailbox you control, for subscriber emails.
- A test host that can serve an image over HTTPS, and one internal image host listed in settings.
- Two Plane users in one workspace: an admin and a member. A third user who is a Guest. A fourth user who is a member of only one project.
- Two projects with work items: for example `WEB` and `API`, each with items labelled `feature`, `bug` and one unlabelled.

## Enable the feature locally

1. Set the instance flag and start the stack:
   - `RELEASES_ENABLED=1` in `apps/api/.env`.
   - `pnpm dev` for the web, admin, space and live apps; API via `docker-compose-local.yml` on `:8000`.
2. As the workspace admin, open workspace settings → Changelog. Turn the changelog on. This generates the widget key and identity secret (US7 AS1).
3. Set `RELEASES_ENABLED` for the workspace via the admin path defined in `plan.md` (R-09), since the workspace rollout flag is off by default.

## Test commands

- Backend unit and contract tests (Docker, the authoritative run):
  - `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit`
  - `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract`
- Full backend suite: `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`
- Migrations: `cd apps/api && uv run python manage.py makemigrations --check --dry-run`
- Translations: `pnpm --filter=@plane/i18n sync:check`
- Frontend checks: `pnpm check` (format, lint, types).
- Widget package: its own Vitest run, if the package defines one.

---

## Scenario 1: Assemble a cross-project release (US1, SC-001)

**Steps**
1. As the non-member release manager, create a release `Web 3.8.0` with target date `2027-03-22`.
2. Add 5 items with the search picker. Only items in projects you belong to appear in the picker (FR-005).
3. Paste a list of 46 values: identifiers and links spanning several projects, plus one unknown identifier (`WEB-99999`).
4. Invite a product marketer as an editor.

**Expected**
- The paste dialog shows the unknown identifier with reason `not_found` and does not block the other rows (FR-007).
- 45 new rows are added, 46 minus the unknown (`resolve/` and `items/`, contracts).
- Pasting the same item twice adds it once (Edge Cases).
- Pasting 501 values is refused before lookup with `too_many_values` and the received count (Edge Cases).
- The task completes in under five minutes (SC-001).
- Activity shows `created`, `item_added` for each item, and `editor` changes (FR-065).

## Scenario 2: Draft and edit release notes (US2, SC-002)

**Steps**
1. Add a work item with a description and no release note. Check the row.
2. Add a work item with no description and no release note. Check the row.
3. As an editor who is not a member of the work item's project, edit a note from the release editor.
4. Paste a 2,001-character note and try to save it.
5. Add an image by pasting an image link from a public host, then publish (Scenario 3).

**Expected**
- Row 1 shows the draft from title and first paragraph, labelled *Draft from work item* (FR-015, US2 AS1).
- Row 2 shows the title as the draft (US2 AS2).
- The edit from step 3 is stored on the work item's `release_note` field, and the work item's activity shows the change (FR-016, US2 AS3).
- Step 4 is refused with `note_too_long` (US2 AS4).
- Items labelled `feature`, `improvement`, `bug` and an unlabelled item land in *New*, *Improved*, *Fixed* and *Other* (US2 AS5).
- Drag an item to another section, reorder, and add an intro. Changes persist (US2 AS6, FR-018).

## Scenario 3: Review, schedule and publish (US3, embargo SC-003)

**Steps**
1. Create a minor release `Web 3.9.0` in `draft` with approval on (default).
2. Owner submits. Approver approves. Owner tries to approve their own release in a second run.
3. Schedule it for two minutes in the future, Europe/Oslo time.
4. Open the changelog page, feed and widget as an anonymous reader before the time.
5. Wait for publish. Reload the three surfaces within one minute after the time.
6. Create patch release `Web 3.8.1` and publish it from `draft` with no approval, at a time that is not a working hour.

**Expected**
- Step 1 → 2: status `in_review`, then `approved`. Activity shows submitter and approver (US3 AS1–2).
- Owner approving their own release is refused (FR-022, US3 AS4).
- Step 4: the release is absent from all three surfaces (no title, version, date) (FR-031, US4 AS6).
- Step 5: visible within one minute, with one email per subscriber and one `release.published` webhook (FR-028, US3 AS7, SC-003).
- Retrying the publish job does not send a second email (Edge Cases, `ReleasePublication` constraint).
- Step 6: published without review. Activity records the publisher (US3 AS9).
- Renaming the published release updates the pages at once with no email (FR-011, US3 AS11).
- Turning approval off lets a major release publish without an approver (US3 AS10, US7 AS5).

## Scenario 4: Public changelog, release pages and feed (US4, SC-004)

**Steps**
1. Publish two releases.
2. In a signed-out browser, open `https://<space-host>/<slug>/changelog`, the release page, and `feed.xml`.
3. Publish 51 releases in a test workspace and fetch the feed.
4. Archive one release and reload its page and the feed.
5. Turn the changelog off and open the URL.

**Expected**
- Newest first with sections, images and reaction counts (FR-039).
- Release page shows version, date, sections and notes (US4 AS2).
- Feed has exactly 50 entries, newest first, each with full notes (FR-041, US4 AS3).
- Archived release: 404 on its page and absent from page and feed (FR-012).
- Changelog off: 404 (US4 AS5).
- Public responses carry `Cache-Control: public, s-maxage=60`. Edits show within one minute (FR-070, FR-071).
- Edge TTFB under 200 ms p95 and widget under 150 ms p95 (SC-004), measured with the load test described in `tasks.md`.

## Scenario 5: Preview for signed-in staff (US5)

**Steps**
1. As a signed-in Member, open the changelog while a draft exists.
2. Sign out and reload.
3. Sign in as a Guest and reload.
4. Open the widget as a Member on a staging page.

**Expected**
- Draft appears with a *Preview* ribbon (FR-044, US5 AS1).
- Anonymous: no draft, in-review, approved or scheduled release appears (US5 AS2).
- Guest: no unpublished release appears (US5 AS3, FR-045).
- Widget shows unpublished releases with the ribbon for the Member only (US5 AS4).
- Preview responses are `Cache-Control: private, no-store`, and a second anonymous request never receives preview content (FR-045).

## Scenario 6: Email subscriptions (US6)

**Steps**
1. Submit your address on the changelog page.
2. Click the confirmation link within 48 hours.
3. Publish a release with one audience-targeted section (Scenario 7 sets this up).
4. Unsubscribe with the link in the email, then publish another release.
5. Subscribe, wait more than 48 hours, click the link (or fake the clock in a test).

**Expected**
- The subscriber is inactive until confirmed (US6 AS1).
- Expired link returns `expired` and offers a new confirmation (US6 AS2, Edge Cases).
- Exactly one email per confirmed subscriber per release (US6 AS3).
- Targeted content is absent from the email (US6 AS4, FR-047).
- The unsubscribe link works without sign-in (FR-048). The next publish sends nothing (US6 AS5).
- With 1,200 subscribers, the publish spreads work into batches of at most 500 (US6 AS6, FR-049). Check the Celery task log.

## Scenario 7: Audiences (US9, SC-006)

**Steps**
1. As an admin, define audience `enterprise`.
2. Target one section to `enterprise`. Target one item in an untargeted section to `enterprise`.
3. Check the changelog page, feed, subscriber email and widget for: an anonymous reader; an identified reader without `enterprise`; an identified reader with `enterprise` in the token.

**Expected**
- Section is marked targeted in preview and published release (US9 AS1).
- Anonymous reader and no-audience reader: section and targeted item absent, untargeted section still shown (US9 AS2, AS4, FR-040).
- Reader with `enterprise` in a valid token: section shown in the widget (US9 AS3).
- Release with every section targeted: shown with no content for anonymous readers, and hidden from the widget for them (US9 AS5).
- Zero audience content leaks to readers outside the audience (SC-006).

## Scenario 8: Settings and permissions (US7)

**Steps**
1. As a Member, open changelog settings.
2. As an admin, change the title, accent color, internal image host and approvers.
3. Regenerate the widget key. Try the old key.
4. Regenerate the identity secret. Try an old token.

**Expected**
- Member can view but not edit (US7 AS2, FR-064).
- Changes appear on the changelog page (US7 AS1 and page).
- Regenerating the widget key: old key refused at once (FR-050, US8 AS3).
- Regenerating the identity secret: old tokens treated as anonymous (FR-054).
- If no feedback project is set, the settings page shows a warning (FR-058).

## Scenario 9: Widget and identity (US8, SC-010)

**Steps**
1. Paste the snippet into a test page.
2. Load as anonymous: badge, unread count and up to 20 entries.
3. Mint a token for `sub=cust-1` with `aud_keys=["enterprise"]`, valid 1 hour. Identify the reader.
4. Mint a token with `exp` more than 24 hours away. Mint a token with an invalid signature. Mint an expired token.
5. React with an emoji. React again. Submit feedback on an entry.

**Expected**
- Snippet shows the workspace and public widget key (US8 AS1).
- Badge, unread count and 20 entries (US8 AS2).
- The 24-hour token is refused (Edge Cases). The bad-signature and expired tokens are treated as anonymous (US8 AS5, FR-053).
- The identified reader sees the `enterprise` section (US8 AS4).
- The second reaction replaces the first (US8 AS6).
- Feedback creates an intake item titled `Feedback on Web 3.9.0 — <entry>` in the feedback project, with the reader's name and email as requester and the release linked (US8 AS7).
- Anonymous feedback is refused (US8 AS8).

## Scenario 10: CI API (US10)

**Steps**
1. With a Member's API key, create a release, add 10 items by identifier, read the list back.
2. With a Guest's API key, try to create a release.
3. Send 501 identifiers in one request.

**Expected**
- Release and items exist. The activity feed names the key's user and marks `via_api_key` (US10 AS1, FR-066).
- Guest request refused with 403 (US10 AS2).
- 501 identifiers refused with `too_many_values` (US10 AS3).

## Scenario 11: Image copy and publish log (FR-032 to FR-036, SC-007)

**Steps**
1. Add notes with images from: a public host returning `application/octet-stream` with valid PNG bytes; an HTML file served as `image/png`; an image over 10 MB; a host that times out; a private IP not in internal hosts; an internal host listed in settings.
2. Publish the release. Open the publish log as an editor, then as a Member who is not an editor.

**Expected**
- Valid PNG with the octet-stream type is copied and the note points at Plane storage (FR-033).
- HTML served as an image is refused. The original link stays and the log records the URL, status and first 200 bytes (FR-035, Edge Cases).
- Over-size, timed-out and private-network images are refused and logged (Edge Cases).
- The internal-host image is copied (FR-034).
- Editor and admin see the log; the Member who is not an editor is refused (FR-036).
- At least 95% of common-host images copy successfully (SC-007).

## Scenario 12: Concurrency and retries (Edge Cases)

- Two approvers approve at the same moment: release ends `approved` once, and the feed records the first approval.
- Two editors save the same note at the same moment: the later save wins; the earlier value is in activity.
- Schedule a time in the past: release publishes at once.
- Reschedule later: the earlier time no longer applies.
- Archive a scheduled release: schedule cancelled, release archived.
- Turn the changelog off while published: URLs 404; turning it on restores them.
- Regenerate the widget key while a widget is loaded: next request shows the error state.

## Done when

- All scenarios above pass on a local stack, and backend tests pass in the Docker test stack.
- The publish worker lag stays under one minute in the test environment.
- `makemigrations --check` reports no changes and `migrations_lockfile.txt` matches.
- `pnpm check` and `pnpm --filter=@plane/i18n sync:check` pass.

---

## Coverage record

Recorded during T159. Each scenario lists the acceptance behaviour, the automated test that covers it (paths under `apps/api/plane/tests/`, or `packages/changelog-widget/src/__tests__/`), and any gap. Test names are the function names in those files. "Partial" means the behaviour is only covered indirectly or one assertion is missing. No `apps/web` or `apps/space` release UI tests exist, so every UI-only step is a gap and needs a manual check on a local stack.

Gap kinds: **UI** (browser behaviour, no automated test), **env** (needs a running deployment or real timing), **untested** (code exists, no test asserts it).

| Scenario | Behaviour | Covered by | Status |
|---|---|---|---|
| 1 | Cross-project resolve, unknown values reported, duplicates added once, 500-value limit | `unit/release/test_paste.py` (`test_resolves_across_projects_and_reports_unknown_values`, `test_duplicates_are_added_once`, `test_refuses_more_than_500_values_before_any_lookup`); `contract/release/test_items.py::test_more_than_500_values_is_400_with_received_count` | Covered |
| 1 | Picker limited to member projects (FR-005) | `contract/release/test_items.py::test_picker_search_only_covers_projects_the_caller_belongs_to` | Covered |
| 1 | `created` activity on create | `contract/release/test_releases_crud.py::test_member_creates_release_and_becomes_owner_with_created_activity` | Covered |
| 1 | `item_added` per item | `contract/release/test_items.py` (resolve then add) | Partial (activity row count not asserted) |
| 1 | `editor` activity when an editor is added | none | Gap: untested |
| 1 | Paste dialog and picker UI; five-minute task time (SC-001) | none | Gap: UI, env |
| 2 | Draft from title and first paragraph, shown as draft | `unit/release/test_drafts.py`; `contract/release/test_items.py::test_row_without_note_shows_a_draft_from_the_work_item` | Covered |
| 2 | Note edit by a non-project editor writes the work item activity | `contract/release/test_notes.py::test_editor_who_is_not_a_project_member_saves_and_work_item_activity_is_written` | Covered |
| 2 | 2,001 characters refused, 2,000 accepted | `contract/release/test_notes.py` (`test_note_over_2000_characters_is_refused`, `test_note_of_exactly_2000_characters_is_saved`) | Covered |
| 2 | Labels map to New, Improved, Fixed, Other | `unit/release/test_sections.py` (`test_default_map_groups_feature_improvement_and_bug`, `test_unmapped_labels_have_no_section`) | Partial (the "Other" display name is not asserted) |
| 2 | Drag, reorder and intro persist | `contract/release/test_items.py::test_move_item_to_a_section_and_reorder_sections` | Partial (intro persistence not asserted) |
| 2 | Note editing and paste UI | none | Gap: UI |
| 3 | Submit, approve, status and activity | `unit/release/test_transitions.py`; `contract/release/test_transitions.py::test_submit_then_approve_returns_200_with_detail` | Covered |
| 3 | Owner cannot approve own release | `contract/release/test_transitions.py::test_owner_cannot_approve_own_release_with_403` | Covered |
| 3 | Schedule in Europe/Oslo time stored as an instant and zone | `unit/release/test_transitions.py::test_schedule_in_the_future_stores_utc_instant_and_zone` | Covered |
| 3 | Absent from page, feed and widget before publish time | `contract/release/test_public_changelog.py::test_scheduled_release_is_absent_entirely`; feed and widget absence not asserted | Partial |
| 3 | Publish within one minute, one email per subscriber, one webhook | `unit/bg_tasks/test_release_publish.py::test_scheduled_release_is_published_within_one_tick`, `test_one_send_per_active_webhook_with_release_published_event`; `unit/bg_tasks/test_release_email.py::test_one_email_per_subscriber_with_list_unsubscribe_headers` | Covered (logic). Real one-minute lag: env |
| 3 | Retry does not send a second email or create a second publication | `unit/bg_tasks/test_release_publish.py` (`test_a_retried_tick_creates_no_second_publication`, `test_webhook_sent_at_is_set_once`) | Partial (retry of the email task itself not asserted) |
| 3 | Patch release publishes from draft without approval | `unit/release/test_transitions.py::test_patch_release_publishes_from_draft_without_approval` | Covered |
| 3 | Publisher recorded in activity | none explicit | Partial |
| 3 | Rename of a published release shows at once with no email | `contract/release/test_public_changelog.py::test_rename_shows_at_once_from_the_live_row` | Partial (no-email assertion missing) |
| 3 | Approval off lets a major release publish without approver | `unit/release/test_transitions.py::test_major_release_publishes_from_draft_when_approval_is_off` | Covered |
| 4 | Newest first, sections, images, reaction counts | `contract/release/test_public_changelog.py::test_anonymous_list_is_newest_first_with_branding_and_public_cache` | Covered |
| 4 | Release page returns the entry | `contract/release/test_public_changelog.py::test_release_page_returns_the_entry` | Covered |
| 4 | Feed: 50 entries, newest first, RSS and Atom | `contract/release/test_public_changelog.py::test_feed_is_limited_to_fifty_releases`; `unit/release/test_feed.py` | Covered |
| 4 | Archived release 404 and absent from page and feed | `contract/release/test_public_changelog.py::test_archived_is_404_and_absent_from_list_and_feed` | Covered |
| 4 | Changelog off gives 404 | `contract/release/test_public_changelog.py::test_changelog_off_is_404_with_no_body`; `test_feed_is_404_when_changelog_off` | Covered |
| 4 | Public cache header; edits visible within one minute | `contract/release/test_public_changelog.py` (public cache assertion); `unit/release/test_cache.py` (version bump) | Partial (end-to-end edit lag: env) |
| 4 | Signed-out page rendering in browser | none | Gap: UI |
| 4 | Edge TTFB under 200 ms p95 | none | Gap: env (see T160) |
| 5 | Member sees draft with preview flag and `private, no-store` | `contract/release/test_preview.py::test_member_sees_draft_with_preview_flag_and_no_store` | Covered |
| 5 | Anonymous and Guest never see draft | `contract/release/test_preview.py::test_anonymous_and_guest_never_see_the_draft` | Covered |
| 5 | Preview content never reaches a shared cache entry | `contract/release/test_preview.py` (`test_preview_payload_never_reaches_the_shared_cache`, `test_anonymous_public_response_is_unchanged_by_preview_reads`) | Covered |
| 5 | Preview ribbon in page | none | Gap: UI |
| 5 | Widget preview for a Member | none in `test_widget.py`; visibility logic only in `unit/release/test_visibility.py` | Gap: untested at the widget route |
| 6 | Subscriber inactive until confirmed | `unit/bg_tasks/test_release_email.py::test_unconfirmed_and_unsubscribed_are_not_eligible` | Covered |
| 6 | Expired link 410 with resend; 48 h single-use token | `contract/release/test_subscriptions.py` (`test_expired_token_is_410_with_resend`, `test_confirm_within_48_hours_then_token_is_single_use`) | Covered |
| 6 | Exactly one email per confirmed subscriber per release | `unit/bg_tasks/test_release_email.py`; `contract/release/test_subscriptions.py::test_duplicate_subscribe_creates_no_second_row_and_sends_no_second_email` | Covered |
| 6 | Targeted content absent from email | `unit/bg_tasks/test_release_email.py::test_targeted_content_is_removed_from_the_email` | Covered |
| 6 | Unsubscribe without sign-in; no send after unsubscribe | `contract/release/test_subscriptions.py::test_unsubscribe_by_get_and_post_is_200_and_repeatable`; `unit/bg_tasks/test_release_email.py::test_unsubscribed_before_send_is_skipped` | Covered |
| 6 | 1,200 subscribers in batches of at most 500 | `unit/bg_tasks/test_release_email.py` (`test_batches_are_at_most_500`, `test_one_batch_task_per_500_and_claimed_once_per_publication`) | Partial (no run with 1,200 real rows; Celery log not checked) |
| 7 | Targeted section marked in preview and published | `contract/release/test_preview.py::test_targeted_section_is_marked_in_preview_without_content` | Covered |
| 7 | Anonymous and no-audience readers do not see targeted content | `contract/release/test_audiences.py::test_targeted_section_is_absent_for_anonymous_and_present_for_identified_reader`, `test_reader_without_the_audience_does_not_see_the_targeted_item` | Covered (page, widget and email); feed coverage Partial |
| 7 | Identified reader with audience key sees the section | `contract/release/test_widget.py::test_identified_reader_sees_targeted_entries_with_unread_count`; `unit/release/test_identity.py::test_valid_token_is_accepted` | Covered |
| 7 | Release with every section targeted is omitted from the widget | `contract/release/test_widget.py::test_fully_targeted_release_is_omitted_from_the_widget` | Covered |
| 7 | Zero leak across all surfaces (SC-006) | per-surface tests above; no single cross-surface test | Partial |
| 8 | Member view-only, Admin edits, invalid colour refused | `contract/release/test_settings.py` (`test_member_can_read_but_not_write`, `test_invalid_accent_colour_is_400`) | Covered |
| 8 | Widget key regeneration: old key refused at once | `contract/release/test_widget.py::test_regenerated_key_fails_at_once`; `unit/release/test_settings.py::test_regenerate_widget_key_replaces_the_old_key` | Covered |
| 8 | Identity secret regeneration: old tokens anonymous | `unit/release/test_settings.py::test_regenerate_identity_secret_replaces_the_old_secret`; `unit/release/test_identity.py::test_wrong_secret_is_anonymous` | Partial (no end-to-end token-after-regenerate test) |
| 8 | Feedback project warning (FR-058) on settings | none (`feedback_project_warning` is built in `plane/utils/release/settings.py` and not asserted) | Gap: untested |
| 8 | Changes appear on the changelog page | none explicit | Partial |
| 9 | Snippet and widget load in the host page | `packages/changelog-widget/src/__tests__/index.test.ts`, `widget.test.ts`, `render.test.ts`, `api.test.ts` (Vitest) | Partial (real host page: manual) |
| 9 | Anonymous badge, no unread count, up to 20 entries | `contract/release/test_widget.py::test_anonymous_entries_are_public_cacheable_without_unread_count` | Covered |
| 9 | 24-hour token refused; bad signature and expired treated as anonymous | `unit/release/test_identity.py` (`test_lifetime_over_24_hours_is_refused`, `test_tampered_token_is_anonymous`, `test_expired_token_is_anonymous`) | Covered |
| 9 | Second reaction replaces the first | `contract/release/test_widget.py::test_identified_reaction_replaces_previous_one` | Covered |
| 9 | Emoji outside the allow-list refused | `contract/release/test_widget.py::test_emoji_outside_allow_list_is_400` | Covered |
| 9 | Feedback creates intake item with release linked | `contract/release/test_widget.py::test_feedback_creates_intake_item_in_feedback_project` | Covered |
| 9 | Anonymous feedback refused | `contract/release/test_widget.py::test_anonymous_feedback_is_403` | Covered |
| 9 | Badge and unread count rendering | `packages/changelog-widget` Vitest (render) | Partial |
| 10 | Member key creates release and adds 10 items, activity names key user | `contract/release/test_ci_api.py` (`test_member_key_creates_release_and_adds_ten_items`, `test_activity_names_the_key_user_with_via_api_key`) | Covered |
| 10 | Guest key refused with 403 | `contract/release/test_ci_api.py::test_guest_key_is_403` | Covered |
| 10 | 501 identifiers refused before lookup | `contract/release/test_ci_api.py::test_more_than_500_identifiers_is_400_before_lookup` | Covered |
| 11 | Octet-stream PNG accepted by content, not declared type | `unit/release/test_image_guard.py::test_declared_image_content_is_not_trusted`; `unit/release/test_image_guard_fetch.py::test_success_returns_detected_type_not_declared_type` | Covered |
| 11 | HTML served as image refused with preview in log | `unit/release/test_image_guard_fetch.py::test_html_with_an_image_header_is_refused_and_previewed` | Covered |
| 11 | Over-size, timed-out and private-network images refused | `unit/release/test_image_guard_fetch.py` (`test_body_past_the_size_cap_is_refused`, `test_timeout_is_reported_as_timeout`); `unit/release/test_image_guard_fetch.py::test_private_and_link_local_addresses_are_refused` | Covered |
| 11 | Internal host allowed to resolve privately | `unit/release/test_image_guard_fetch.py::test_internal_host_is_allowed_to_resolve_privately` | Covered |
| 11 | Publish log readable by editor and admin, refused to others | `contract/release/test_items.py` (`test_publish_log_is_limited_to_owner_editors_and_admins`, `test_editor_can_read_publish_log`) | Covered |
| 11 | Private image link kept as link and logged at publish | `unit/bg_tasks/test_release_publish.py::test_private_image_link_is_kept_and_logged` | Covered |
| 11 | At least 95% of common-host images copy (SC-007) | none (needs live public hosts) | Gap: env |
| 12 | Two approvers approve at once: release ends `approved` once | `unit/release/test_transitions.py::test_second_approval_records_nothing_new` (sequential, not concurrent) | Partial |
| 12 | Two editors save the same note: later save wins | none | Gap: untested |
| 12 | Schedule in the past publishes at once | `unit/release/test_transitions.py::test_past_publish_time_publishes_now` | Covered |
| 12 | Reschedule later replaces the earlier time | none | Gap: untested |
| 12 | Archive a scheduled release cancels the schedule | `unit/release/test_transitions.py::test_owner_archives_and_cancels_schedule` | Covered |
| 12 | Changelog off while published 404, then on restores | `contract/release/test_public_changelog.py::test_changelog_off_is_404` (on-again not asserted) | Partial |
| 12 | Widget key regenerated while loaded shows error state | `contract/release/test_widget.py::test_regenerated_key_fails_at_once` (server side; widget error state is UI) | Partial |

### Gap summary

- **UI, not automated** (all of Scenarios 1 to 5 and 9 UI steps): release editor, paste dialog, picker, public pages, preview ribbon and widget badge. Manual check on a local stack (`pnpm dev`, Docker API) is required.
- **Env** (needs a deployed or load-tested stack): one-minute publish lag, 1,200-subscriber run, SC-001 timing, SC-004 TTFB, SC-007 image success rate. See the measurement record below.
- **Untested code paths**: the editor-change activity; the `feedback_project_warning` flag on settings; the reschedule path; the last-write-wins note save; the widget route for Member preview; concurrent approve and save (only sequential idempotence is tested).

The remaining gaps are listed here and are not in the Notes section of `tasks.md`.

## Measurement record (T160)

**Local origin measurement only (2026-12-24).** The client (curl) and the API ran on one host, with no edge, CDN or TLS in front. These figures bound the origin component. They do not establish SC-004 at the edge, and SC-004 is not claimed as met.

Setup:
- Host: x86_64 EC2 instance, Amazon Linux 2023, Docker 25.0.5.
- Stack: `docker-compose-local.yml` with Postgres 15.7 (`plane-db`), Valkey 7.2.11 (`plane-redis`) and the API served by Django `runserver` (dev server, not gunicorn). `RELEASES_ENABLED=1`. The Django cache is `django_redis` on Redis, so the Redis cache was on.
- Data: one workspace with 50 published releases, each with one section and three items with notes, created through `create_release`, `add_items` and `apply_transition(action="publish")`. One widget key from `regenerate_widget_key`.
- Method: one warm-up request per endpoint, then 300 sequential requests per endpoint with `curl -w '%{time_total}'` from the host. p95 is nearest-rank on the sorted times.

| Endpoint | Requests | HTTP 200 | p95 | Median |
| --- | --- | --- | --- | --- |
| `GET /api/public/workspaces/<slug>/changelog/` (default `limit`=20) | 300 | 300 | 35.2 ms | 22.3 ms |
| `GET /api/public/widget/<slug>/entries/` with `X-Changelog-Widget-Key` | 300 | 300 | 33.8 ms | 24.6 ms |

Cache observation: Valkey `INFO stats` keyspace counters were read before and after each run. Both runs recorded 0 misses. The widget run recorded 600 hits, which is 2 cache lookups per request (version and content). The changelog run recorded 900 hits, which is 3 per request (throttle counter, version and content). Taken together, the counters show every response was served from stored content (300 of 300, 100%) during the steady-state runs. The counters are instance-wide, and nothing else was running on that Redis. This is inferred from the miss count and was not seen per response.

Against the targets, the origin p95 is under 200 ms for the changelog page and under 150 ms for the widget. This is origin only and says nothing about edge TTFB.

Findings from this run:
- Fixed after the run: the public changelog views had DRF's global `AnonRateThrottle` (`30/minute` per client IP), which returned 429 for most requests in the first run, even with a warm cache. They now use `PublicReadThrottle` (`600/minute` per client IP, `apps/api/plane/throttles/release.py`), and `test_many_anonymous_reads_from_one_address_are_not_throttled` covers it. The timed numbers above came from a `/tmp` copy with the anon rate raised, so they are still valid for origin latency, but the timed run has not been repeated against the fixed code.
- Fixed after the run: the `SECRET_KEY` warning string in `apps/api/plane/settings/common.py` had lost its closing quotes in the working tree. It is restored to match `HEAD`, and the release test set passes (349 tests) after the fix.
