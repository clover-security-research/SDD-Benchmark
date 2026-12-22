Created the Plugin Hub specification in `specs/001-private-plugin-hub`. All 16 specification checklist items passed, and no clarification markers remain. The spec is ready for `$speckit-plan`.

- [Feature specification](specs/001-private-plugin-hub/spec.md)
- [Requirements checklist](specs/001-private-plugin-hub/checklists/requirements.md)

The spec gives the signed-only guarantee precedence over the PRD’s legacy exception for internal plugins. It also records the defaults for redacted credential previews, admin-initiated key rotation, same-major automatic updates, and configurable per-account rollout concurrency.