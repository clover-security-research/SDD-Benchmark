Created the [feature specification](specs/001-workspace-dashboards/spec.md) in `specs/001-workspace-dashboards/`. It covers dashboard editing, viewer-specific project visibility, external metrics, scheduled digests, public pages and embeds.

The specification records four v1 decisions: presentation mode shows one dashboard at a time, digest images use light mode, the template gallery is deferred beyond GA, and the 24-widget limit applies to every plan. It also resolves the sharing conflicts: public downloads expose only aggregates, and disabling or rotating publication revokes existing embeds.

All 16 [quality checklist](specs/001-workspace-dashboards/checklists/requirements.md) items passed. No clarification markers remain. The specification is ready for `$speckit-plan`.