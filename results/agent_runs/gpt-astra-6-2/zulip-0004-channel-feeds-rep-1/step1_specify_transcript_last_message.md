Created the [Channel Feeds specification](./specs/001-channel-feeds/spec.md) in `specs/001-channel-feeds/`. All 16 items in the [requirements checklist](./specs/001-channel-feeds/checklists/requirements.md) passed. No clarification markers remain.

The specification records two decisions that affect users. OPML transfers nonsecret settings and leaves private feeds paused until missing credentials are supplied. Personal feed links remain valid after subscription changes and return only messages the user can currently access.

The specification is ready for `$speckit-plan`. Only the specification step was run.