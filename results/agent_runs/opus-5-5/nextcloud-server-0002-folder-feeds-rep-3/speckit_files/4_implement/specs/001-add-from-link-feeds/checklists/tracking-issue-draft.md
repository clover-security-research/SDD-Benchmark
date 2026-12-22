# Tracking issue draft: Add from link and folder feeds

> Draft for the contributor to open on GitHub. Not posted by the agent.

## What

*New → Add from link* downloads a file from an `http(s)` URL into the current folder in the background.
*Keep this up to date* turns such a link into a **folder feed** that re-fetches the URL on a schedule or when
an outside system calls the feed's trigger URL, and keeps one file current (earlier content becomes a version).

Feeds are shared by every folder member with create permission, run on behalf of the member who set them up,
stop when that person loses access, reach only public addresses plus admin-approved internal hosts, respect
admin size / daily transfer limits and are recorded in Activity and the admin audit log.

## Why a tracking issue

The feature touches several subsystems (core HTTP client, Files backend, Files frontend, background jobs,
notifications, activity, admin audit) and adds a public core API constant
(`OCP\Http\Client\IClient::OPTION_LOCAL_ADDRESS_POLICY`). Aligning on the direction before review avoids
rework.

## Proposed PR split

1. **core**: `IClient::OPTION_LOCAL_ADDRESS_POLICY`, `IpAddressClassifier::classify()`, policy-aware
   `DnsPinMiddleware` + tests.
2. **files (backend, US1 + US5)**: migration, entities, address validator, fetcher, link download job, OCS
   `links` endpoints, notifications, settings lexicon + admin endpoint, audit.
3. **files (backend, US2/US3/US6)**: feeds CRUD, scheduler/run jobs, run guard, versions-in-place, budget,
   lifecycle listeners, activity.
4. **files (backend, US4)**: trigger controller, token, signature, rate limit, Behat contract tests.
5. **files (frontend)**: New-menu dialog, placeholder, Feeds sidebar tab, admin settings section.

## Deviations from the PRD (Draft v0.7)

- Unsigned trigger calls may only override the URL within the saved site (scheme, host, port); cross-site
  overrides need a valid signature, are address-checked and never receive saved credentials.
- Trigger URLs carry an unguessable per-feed token instead of the sequential feed ID.
- The address check is repeated at every run, every redirect hop and every connection; only listed internal
  hosts may reach private addresses; loopback, link-local and unspecified addresses are never reachable.
- Saved credentials stay bound to their scheme/host/port; changing the site discards them.
- Deleting a creator's account pauses their feeds (members can resume and take over) instead of reassigning
  them to the folder owner.
- The creator's access is re-checked before every run (group membership, share expiry and parent share
  changes have no dedicated event).
- Size and budget limits are enforced on bytes actually received; parallel runs reserve budget up front.
- Federated shares are excluded as feed targets alongside Team folders and external storage.

## Notes

- PSR-4 mapping `OCA\Files\` → `../lib/` in `apps/files/composer/composer.json` already covers the new
  `OCA\Files\Service\Feed` namespace; no change needed. The app uses `classmap-authoritative`, so the class map
  must be regenerated with `build/autoloaderchecker.sh` whenever PHP files are added.
- Estimated size: 6–8k changed lines including tests, hence the split above.

---

Assisted by ClaudeCode:claude-opus-5-5
