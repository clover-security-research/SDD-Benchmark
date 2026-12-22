Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0006-data-rooms-speckit-20261209-055959-7d9fe3/specs/001-add-data-rooms/tasks.md) for Data Rooms. All **51 tasks** passed checklist validation for sequential IDs, story labels and file paths. The plan identifies **18 parallelizable tasks**, including test work in every story.

| Story | Tasks | Independent test |
|---|---:|---|
| US1 · Open a room | 8 | Create from owned, shared and team folders, reject overlapping roots, and verify lifecycle, ownership transfer and source preservation. |
| US2 · Private bidder views | 6 | Compare two groups’ previews, navigation, search and direct lookups, then verify binary and export isolation after US4. |
| US3 · Sign-in and NDA | 7 | Compare invited and unknown email requests, check code and session expiry, and verify renewed acceptance after NDA replacement. |
| US4 · Documents and index | 8 | Compare watermarks for two visitors and verify both index formats after reordering and revision. |
| US5 · Bidder team | 4 | Verify lead actions, cross-group denial, and concurrent participant-cap and last-lead checks. |
| US6 · Activity and CRM | 8 | Compare Activity, CSV and the feed, then verify signatures, retries and local recording during endpoint failure. |

The suggested **internal MVP** is setup, foundation and US1. The first visitor-ready increment adds US2 through US4.