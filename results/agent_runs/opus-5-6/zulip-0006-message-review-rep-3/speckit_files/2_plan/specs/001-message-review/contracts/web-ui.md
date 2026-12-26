# Contract: Web app

**Message feed (sender)**: The held message appears in its conversation with **Waiting for review** or **In review**, and edit and withdraw actions. If it mentions people: "People you mentioned will be notified once it is approved." After rejection: "Your message to #channel was not approved", the reason, and **Dismiss**. After withdrawal, a banner offers **Restore to compose box**; if files were deleted it asks to attach them again.

**Compose**: At the limit, an error banner is shown and the text stays in the box.

**Review queue** (`#review`): A left sidebar view with a live count, shown when `is_reviewer` is true or there are items. Oldest first. Each item shows what FR-024 lists. Actions: Claim, Release, Hand off, Approve, Approve & trust, Reject, and checkboxes for bulk actions. After a bulk action, a banner lists what wasn't resolved and why. If an item changed, its new version replaces the old one with a notice. A **Recently rejected** filter shows content still kept.

**Channel settings, Permissions tab, new "Review" section**: policy, review group, skip-review group, trusted senders, classifier (inherit, own address, off) with **Test**. Shows when the waiting period is 0 days and "new members" is chosen, when no active reviewer is left, and that an inherited classifier is in use. Organization administrators also see claims (person and age) with **Release**.

**Organization settings, new "Message review" panel** (administrators): default classifier with **Test** and a warning that private channels inherit it, statistics, audit log.

**Editing delivered messages**: For users who would be held, content and topic editing and moving into the channel are disabled with a tooltip explaining why.

**Setup suggestion**: A dismissible banner for administrators (onboarding step `suggest_message_review`) in organizations under 90 days old that don't require invitations and whose general channel has review off.

**Email page**: Works on phones; one primary button for the chosen action, other permitted actions beside it.

All of it must work in light and dark themes, on narrow screens, by keyboard, and be translated.
