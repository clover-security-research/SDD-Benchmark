# Contract: audit log

Logger `jenkins.plugins.catalog.audit` (parent handlers off) writing to `$JENKINS_HOME/logs/plugin-catalog-audit.log`.

Line format: `<ISO-8601 time>|<user>|<action>|<subject>|<outcome>`

Actions (FR-041): `catalog.enabled`, `catalog.disabled`, `entry.added`, `entry.edited`, `entry.removed`, `request.filed`, `request.edited`, `request.approved`, `request.rejected`, `approval.withdrawn`, `site.added`, `site.edited`, `site.deleted`, `site.reordered`, `site.shadowing` (FR-015), `action.queued`, `window.started`, `window.finished`, `install.result`, `upgrade.result`, `rollback.result`.

Rules: user-supplied text has CR/LF/control characters and `|` escaped and is length-capped; tokens and token-bearing URLs never written; automatic policy actions use user `policy`; system events use `SYSTEM`.
