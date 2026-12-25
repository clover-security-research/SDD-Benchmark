Created the [Shared Build Links specification](./specs/001-shared-build-links/spec.md) in `specs/001-shared-build-links/`. All 16 [quality checklist](./specs/001-shared-build-links/checklists/requirements.md) items passed. No clarification markers remain. The specification is ready for `$speckit-plan`.

The main decision was to apply **mandatory expiry to every link**, including links to builds marked **Keep this build forever**. This resolves the conflict between goal G2 and §10.2 in favor of the promise made to recipients and administrators.

The specification also records the rollout assumptions: aborted builds trigger deferred delivery, QR codes are deferred, holder pages use standard Jenkins branding, and the initial eight languages are named explicitly.