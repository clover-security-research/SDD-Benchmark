# Community Links research

All choices below are design decisions for [the specification](spec.md). Validate the proposed extensions during implementation.

## Integration and access

- **Decision** — Follow the bundled engine pattern in `plugins/blog/plugin.rb` for admin registration and the category-custom-settings connector in `plugins/discourse-post-voting`. Provide a dedicated category-scoped route accessible from category navigation when the full editor is unavailable.
- **Rationale** — Category moderators may lack category edit access. Reuse `Guardian#is_category_group_moderator?` and admin checks independently on every action. Exclude partner-derived memberships from bridge administration to prevent delegated sharing. Recheck the group moderation setting at runtime.
- **Alternatives considered** — Granting category edit rights expands authority. A standalone external dashboard duplicates authentication.

## Transport and consent

- **Decision** — Adapt the exact-body signing pattern in `app/jobs/regular/emit_web_hook_event.rb`. Use verified HTTPS for control and event exchange, with separately exchanged high-entropy invitations. Support HTTP for eligible public media. Extend the connection checks in `lib/final_destination/http.rb` and `ssrf_detector.rb` with an optional per-request private destination grant.
- **Rationale** — `FinalDestination.with_url_policy` restricts URLs but cannot grant private connections. Bind exceptions to an admin-approved origin and private address range on this link only, including preactivation discovery. Require separate approval for private upload origins. Validate resolved addresses again at connection and exclude loopback, metadata and link-local targets.
- **Alternatives considered** — Global allowed_internal_hosts changes affect unrelated requests. Ordinary webhooks lack reciprocal consent, ordered replay and removal state.

## Native participation

- **Decision** — Index primary UserEmail fingerprints, use User's skip_email_validation only for inactive staged profiles, and invoke PostCreator with narrowly scoped validation and Guardian bypasses after verifying imports. Preserve normal cooking, jobs and local visibility. Use CategoryModerationGroup for partner authority.
- **Rationale** — `lib/post_creator.rb` import mode and job suppression conflict with notifications and statistics. Keep source and local rewritten raw separately so edits can remap files. Test email-free users against login, invite and staged-account claiming paths.
- **Alternatives considered** — Dummy addresses risk unintended delivery. Direct post inserts bypass normal effects. A shared bot loses author credit.

## Ordering and conflicts

- **Decision** — Use durable per-site streams and exchange progress markers even when idle. Merge by UTC queue time, site UUID and event UUID. Use a separate ordered presentation index for shared replies while preserving stable native post numbers and links. Serialize review decisions at the flag origin.
- **Rationale** — Local posts may already be numbered when earlier partner events arrive. A common ordering index allows convergence without renumbering replies. `Reviewable#perform` protects a local transaction only. First committed decision at the origin defines first resolution. During outages show pending decisions until acknowledged.
- **Alternatives considered** — Arrival order diverges under retries. Independent review actions can trigger irreversible duplicate effects. Waiting for both peers before accepting local writes breaks offline participation.

## Boundaries

- **Decision** — Offer public names only. Allow one live claim per exact category root, choose the deepest eligible root for new topics, and preserve existing mappings forever. Resolve simultaneous duplicate proposals under a pair lock. Treat an outside move as a placement marker, without exporting outside category details.
- **Rationale** — These defaults keep discovery and forwarding bounded. Managers can select their own restricted root and share its opaque identifier through an addressed proposal. An established topic stays associated through moves and removal.
- **Alternatives considered** — Publishing all names leaks private structure. Recomputing ownership from current category can forward to third parties.
