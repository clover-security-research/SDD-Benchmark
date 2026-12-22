# Implementation Plan: Embedded Conversations

**Branch**: `001-embedded-conversations` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-embedded-conversations/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Embedded comments become interactive. A host site signs its reader in to the embed iframe with a short-lived **HS256 JWT reader token** passed by `postMessage`, never in a URL. The forum exchanges it for an in-memory, header-borne **embed session**, which is not a forum session. The forum links the reader `(host, sub)` to one forum account (new accounts are created automatically; existing accounts only after owner confirmation). It then lets the reader comment, edit and delete through a **narrowly-scoped `EmbedReaderGuardian`** that waives only the category create permission, and only for the host's own articles. Visitor views keep using the shared one-minute anonymous cache. Personalized views are never cached (middleware bypass plus `no-store`). Read-restricted topics show a count-only teaser.

Each embeddable host gains an admin-named **host team** (a normal group). The team gets a first-party host page (`/embedding/hosts/:id`) where it can:
- rotate the sign-in key (shown once; the previous key works for 1 hour),
- toggle commenting,
- set the sign-in and feed URLs,
- choose a category from an admin allow-list,
- see feed status and 30-day reporting,
- download a privacy-safe commenter CSV.

Moderation reuses **category moderation groups**, with provenance tracking so only embedding-managed grants are ever removed. A core feed poller (RSS 2.0, Atom 1.0, sitemap; 5 MB; 100 new entries per check) feeds `TopicEmbed.import`. An admin-only **Intranet host** flag allows private-address fetches through a thread-scoped SSRF bypass that is limited to the host's own hostname.

Everything is gated by `embed_conversations_enabled` (off by default). With it off, embedding behaves exactly as today.

## Technical Context

**Language/Version**: Ruby 3.3+ / Rails 8 (server). JavaScript and TypeScript (Ember/Glimmer `.gjs`, platform types in `.ts`) for the forum UI. Vanilla ES2020 for the iframe and host-page scripts (`public/javascripts/embed.js`, `frontend/discourse/scripts/js/embed-*.js`).

**Primary Dependencies**: Existing Discourse subsystems:
- `EmbeddableHost`, `TopicEmbed`, `TopicRetriever`, `EmbedController`
- `Guardian`, `PostCreator`/`PostRevisor`/`PostDestroyer`
- `CategoryModerationGroup`, Reviewables, `StaffActionLogger`/`UserHistory`
- `FinalDestination`/`SSRFDetector`, `UserAvatar.import_url_for_user`, `UserNameSuggester`
- `Middleware::AnonymousCache`, `Service::Base`, FormKit/ui-kit, `ProblemCheck`

Gems: `jwt` (already locked at 3.3.1; added to the `Gemfile` as a direct dependency) and `rss` (already in the `Gemfile`). No new npm packages.

**Storage**: PostgreSQL:
- additive columns on `embeddable_hosts`, `topic_embeds`, `category_moderation_groups`,
- new tables `embeddable_host_categories` and `embed_reader_links`.

Redis is used for handoff nonces and rate limits. Sign-in keys are encrypted at rest with `ActiveSupport::MessageEncryptor` (key derived from `secret_key_base`). See [data-model.md](./data-model.md).

**Testing**:
- RSpec, following `.skills/discourse-writing-rspec-tests`: model, service, request, job, lib, and system specs with page objects.
- QUnit, following `.skills/discourse-writing-js-tests`: acceptance tests for the host page and admin form, and a unit test for the user-menu item.
- The existing `spec/requests/embed_controller_spec.rb` is the regression guard for FR-001.

**Target Platform**: Discourse server (Linux, Puma/Unicorn + Sidekiq). Iframe runs in evergreen browsers with third-party cookies blocked.

**Project Type**: Web application (Rails monolith + Ember front end, core, not a plugin).

**Performance Goals**: SC-003: p95 under 300 ms for comment pages. About one full render per minute for 40k visitor views/min of a single article (the visitor path stays fully anonymous-cacheable). Reader views do a bounded amount of work: one `TopicView` limited by `embed_post_limit`, one link lookup, no N+1 (`includes(:user)`).

**Constraints**:
- No token in URLs. No cookies inside the iframe. No shared caching of personalized output.
- No reader email or IP in anything a team member sees.
- SSRF protections stay on except the admin-granted, hostname-scoped intranet bypass.
- Strings must be translatable and in Sentence case.
- JSON:API Kit is not used or changed.

**Scale/Scope**: About 9 user stories and 42 FRs. Roughly 5 migrations, 2 new models, about 12 services/lib classes, 2 new controllers plus 2 extended ones, 3 jobs, about 4 Ember routes/components, and 2 vanilla scripts.

No **NEEDS CLARIFICATION** items remain. All were resolved in [research.md](./research.md) (R1–R22).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no project principles. As the spec records, the governing constraints are the repository's `CLAUDE.md` rules. They are used as gates here.

| # | Gate (from CLAUDE.md) | Pre-research | Post-design | Evidence |
|---|-----------------------|--------------|-------------|----------|
| G1 | Business logic in `Service::Base` services, not controllers | PASS | PASS | `app/services/embeddable_host/*`, `app/services/embed/*`. Controllers use `run_service`. |
| G2 | Authorization via Guardian (`user.guardian`); state changes via POST/PUT/DELETE | PASS | PASS | `can_manage_embeddable_host?`, `EmbedReaderGuardian`. All mutations are non-GET. The handoff GET only renders a form (research R17). |
| G3 | XSS: escaped output, no `innerHTML` of user data | PASS | PASS | Feed excerpt rendered as `{{}}` in a `<pre>`. Iframe fragments are server-rendered ERB/cooked HTML. |
| G4 | CSRF/`protect_from_forgery` | PASS (justified) | PASS | Iframe endpoints skip CSRF because auth is a header, not a cookie (research R1). First-party pages (`/embedding/*`, `/embed-link/*`, handoff POST) keep CSRF. |
| G5 | SSRF/TLS: `FinalDestination`, validate every redirect hop | PASS | PASS | Feed and article fetch use `FinalDestination` with `validate_uri`. The intranet bypass is hostname-scoped and thread-local (research R11). Avatars are never bypassed. |
| G6 | FormKit for forms; ui-kit primitives; BEM CSS; Sentence-case translatable strings | PASS | PASS | Admin host form (FormKit, extended). Host page built from `DPageHeader`/FormKit/`DButton`. Iframe strings come from server `I18n`. |
| G7 | Model types follow the server | PASS | PASS | `EmbeddingFields` and `UserFields` (`embedding_hosts`) updated with type tests in the same change. |
| G8 | Migrations follow `.skills/discourse-migration` | PASS | PASS | Additive only. No backfill in migrations (a job backfills `topic_embeds.embeddable_host_id`). |
| G9 | Site settings in `config/site_settings.yml`, admin-only | PASS | PASS | Four settings under `embedding:` (research R19). |
| G10 | HTTP codes: 204 for no-content actions, 201 for creates | PASS | PASS | Key create `201`, comment create `201`, feed check/link confirm `204`. Delete comment returns `200` because it returns the refreshed list. |
| G11 | JSON:API Kit changes need owner approval | PASS | PASS | Not touched. |
| G12 | No plugin/library names in core comments | PASS | PASS | Feed parsing is described by format, and the rss-polling plugin is not referenced in code. |
| G13 | Performance: `includes`, `find_each`, `exists?`, bulk ops | PASS | PASS | Backfill uses `find_each`. Reports use aggregate SQL. Reader view preloads users. |

**Result**: All gates pass. No violations, so Complexity Tracking is empty.

## Spec decisions carried into design (made without a stakeholder)

These are recorded in [research.md](./research.md). The ones that change behaviour against a literal reading of the spec or the PRD:

1. **Token delivery by `postMessage` + header session** instead of URL or cookie (R1, R18).
2. **`kid` header** chooses the host when hostnames repeat. Without `kid`, the `host` claim must be unambiguous (R3).
3. **Team moderation depends on `enable_category_group_moderation`**. The feature warns but never turns on the site-wide setting (R9).
4. **`category_moderation_groups.managed_by_embedding`** provenance column, so manual grants are never removed (R9).
5. **Account creation respects `allow_new_registrations`/`invite_only`/`must_approve_users`**. Staged users are unstaged and linked (R15, R16).
6. **Automatic groups cannot be host teams** (R22).
7. **Restricted topics show the teaser** instead of the current `embed_error` when the feature is on. The visitor `Cache-Control` is public only for anonymous requests (R6, R7).
8. **Core feed poller** that does not depend on the rss-polling plugin. Sitemap entries without content are fetched through the existing `RetrieveTopic` job (R10).
9. **Sign-in URL `{return_url}` placeholder** (contracts/embed-js-host-api.md).

## Project Structure

### Documentation (this feature)

```text
specs/001-embedded-conversations/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R22
├── data-model.md        # Phase 1: schema, entities, state transitions
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── reader-token.md        # JWT format and verification
│   ├── embed-js-host-api.md   # DiscourseEmbed options + postMessage protocol
│   ├── embed-reader-api.md    # iframe HTTP API + first-party handoff/link pages
│   └── host-team-api.md       # host team API, admin API extensions, current user payload
├── checklists/requirements.md # (from /speckit-specify)
└── tasks.md             # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
Gemfile                                               # + gem "jwt", require: false
config/
├── site_settings.yml                                 # + 4 embedding settings
├── routes.rb                                         # + /embed/conversation/*, /embedding/hosts*, /embed-link/*
└── locales/{server,client}.en.yml                    # strings, settings, staff log actions, email template
db/migrate/
├── *_add_conversation_columns_to_embeddable_hosts.rb
├── *_create_embeddable_host_categories.rb
├── *_create_embed_reader_links.rb
├── *_add_embeddable_host_id_to_topic_embeds.rb
└── *_add_managed_by_embedding_to_category_moderation_groups.rb
app/
├── models/
│   ├── embeddable_host.rb                            # associations, validations, key helpers, category_options_for
│   ├── embeddable_host_category.rb                   # new
│   ├── embed_reader_link.rb                          # new
│   ├── topic_embed.rb                                # set embeddable_host_id on import
│   ├── group.rb / user.rb / category.rb              # has_many + dependent cleanup
│   └── user_history.rb                               # actions 141–144
├── controllers/
│   ├── embed_controller.rb                           # teaser, cache headers, mount point (feature-gated)
│   ├── embed_conversations_controller.rb             # new: session, comments CRUD, link request, handoff, embed-link
│   ├── embedding_hosts_controller.rb                 # new: host team API
│   └── admin/embeddable_hosts_controller.rb          # team, intranet, allow-lists
├── services/
│   ├── embed/{create_reader_session,resolve_reader,create_comment,update_comment,destroy_comment,
│   │          request_link_confirmation,confirm_reader_link,create_handoff,consume_handoff}.rb
│   ├── embeddable_host/{update_settings,rotate_key,update_admin_fields,sync_team_moderation,
│   │                    poll_feed,report,export_commenters}.rb
│   └── problem_check/embeddable_host_teams.rb
├── serializers/
│   ├── embeddable_host_serializer.rb                 # admin fields (no key material)
│   ├── embeddable_host_team_serializer.rb            # new, explicit allow-list
│   └── current_user_serializer.rb                    # embedding_hosts
├── jobs/
│   ├── scheduled/poll_embeddable_host_feeds.rb       # new, every minute, enqueues due hosts
│   ├── regular/poll_embeddable_host_feed.rb          # new
│   ├── regular/import_embed_reader_avatar.rb         # new (standard SSRF path)
│   └── onceoff or regular/backfill_topic_embed_hosts.rb
├── mailers/user_notifications.rb                     # embed_reader_link email
└── views/embed/
    ├── comments.html.erb                             # mount point when feature on
    ├── _conversation_teaser.html.erb                 # new
    ├── _conversation_comments.html.erb               # new (personalized fragment)
    └── handoff.html.erb                              # new (auto-submit form)
lib/
├── embed/{reader_token,session_token,key_cipher,reader_guardian,feed_parser}.rb   # new
├── guardian/embeddable_host_guardian.rb              # can_manage_embeddable_host?
├── final_destination/ssrf_detector.rb                # with_scoped_internal_hosts
├── middleware/anonymous_cache.rb                     # bypass on Discourse-Embed-Session
└── staff_action_logger.rb                            # log_embed_host_* helpers
public/javascripts/embed.js                           # readerToken/getReaderToken/onSignInRequested + messaging
frontend/discourse/
├── scripts/js/embed-application.js                   # resize after swap (small)
├── scripts/js/embed-conversation.js                  # new: session exchange, composer, edit/delete, handoff
├── app/routes/embedding*.js, app/templates/embedding*.gjs        # host list + host page
├── app/components/embedding-host/{settings-form,key-panel,feed-status,report}.gjs
├── app/routes/embed-link.js, app/templates/embed-link.gjs        # link confirmation page
├── app/components/user-menu/profile-tab-content.gjs  # Embedding item
├── app/models/user.ts                                # UserFields.embedding_hosts (+ type test)
├── admin/components/admin-embedding-host-form.gjs    # team, intranet, allowed categories, feed hostnames
├── admin/models/embedding.ts                         # EmbeddingFields (+ type test)
└── tests/acceptance/{embedding-host-test.gjs,admin-embedding-host-form-test.gjs}
app/assets/stylesheets/embed.scss                     # BEM: .embed-conversation__*
spec/
├── lib/embed/*, lib/final_destination/ssrf_detector_spec.rb, lib/middleware/anonymous_cache_spec.rb
├── models/{embeddable_host,embed_reader_link}_spec.rb
├── services/{embed,embeddable_host}/*_spec.rb
├── requests/{embed_conversations_controller,embedding_hosts_controller,embed_controller,admin/embeddable_hosts_controller}_spec.rb
├── jobs/{poll_embeddable_host_feed,poll_embeddable_host_feeds}_spec.rb
├── fabricators/{embed_reader_link}_fabricator.rb
└── system/embedding_host_page_spec.rb (+ page_objects/pages/embedding_host.rb)
```

**Structure Decision**: Core Rails monolith plus Ember front end, matching where embedding already lives (`app/controllers/embed_controller.rb`, `app/models/embeddable_host.rb`, `frontend/discourse/admin/*embedding*`). The PRD ships the feature in core behind a site setting, so no plugin is created. Host team pages live in the main app (not `/admin`) because team members are usually not staff.

## Phase overview (for `/speckit-tasks`)

1. **Foundation** (blocks everything): settings, migrations, models, `KeyCipher`, `ReaderToken`, `SessionToken`, guardian helpers, UserHistory actions, routes, feature gate.
2. **US1 + US2 (P1)**:
   - session exchange, reader resolution (new account path), avatar job,
   - personalized view and comment create,
   - `embed.js`/iframe script, sign-in button/callback,
   - anonymous cache bypass and headers.
3. **US3 (P1)**: teaser, visitor cache rule, reader `can_see?` per request, submit refusal.
4. **US4 (P2)**: pending links, email confirmation, `/embed-link` page, handoff with staff refusal.
5. **US5 (P2)**: admin fields, host team API and services, host page UI, user-menu item, logging.
6. **US6 (P2)**: `SyncTeamModeration` + provenance, privacy assertions.
7. **US7 (P3)**: feed parser, poller jobs, scoped intranet bypass, feed status UI, check now.
8. **US8 (P3)**: edit/delete endpoints.
9. **US9 (P3)**: report and CSV export.
10. **Rollout**: problem check, docs for host snippets, `bin/lint --fix` on changed files.

## Risks & mitigations

| Risk | Mitigation |
|------|------------|
| Personalized output leaks through a cache (G4/SC-007) | Middleware bypass on the header, `no-store` on every conversation response, visitor cache only when `current_user` is nil. Request specs assert the headers and that `AnonymousCache` does not store the response. |
| A key holder impersonates existing or staff accounts (SC-009) | Owner confirmation for existing emails. Handoff refuses staff. The embed session is never a forum session. |
| A team escalates moderation scope | Admin category allow-list, no automatic groups, provenance-aware reconciliation. |
| Intranet bypass leaks to other fetch paths | Thread-local scope, exact-hostname match, avatar job outside the scope, spec coverage for redirect to another host. |
| `secret_key_base` rotation breaks keys | The host page shows "regenerate key". Readers degrade to visitor. |
| Feed parsing CPU/memory | 5 MB streaming cap, 100 new entries per check, per-host mutex, Sidekiq low priority queue. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Section intentionally empty.
