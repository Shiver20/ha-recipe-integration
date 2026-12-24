---
id: 20261224-local-collection-layout
status: accepted
rule: AGENTS.md
---

# Lay the integration out as a local collection instead of a polled device

## Context

The blueprint assumes a device behind an API: a client in `api/`, a coordinator that polls it, and entities that read
the coordinator. This integration keeps recipes the user enters, shows them on its own sidebar page and, in version 1,
has no entities. Home Assistant's `Store` cannot live in `api/` or `logic/`, because neither may import
`homeassistant`.

## Decision

Three packages join the permitted list: `storage/` owns the recipes and later the image files, `web_api/` holds the
WebSocket commands and later the image view, and `frontend/` registers the sidebar panel and ships its JavaScript.
The data model and portion scaling go in `logic/`. `api/` returns only for the link import, to fetch recipe pages.

- **Every logged-in user may edit recipes.** The WebSocket commands are therefore our own: Home Assistant's
  `StorageCollectionWebsocket` restricts create, update and delete to admins.
- **Each change is saved immediately**, not after the ten-second delay of Home Assistant's storage collections.
- **The panel is plain JavaScript with a vendored copy of Lit**, without a build step.
- **Images get their own authenticated view** with signed URLs. Home Assistant's `image_upload` serves without a login.

## Consequences

- The demo client, coordinator, entity platforms, service action and credentials form are removed, and existing config
  entries have to be added again.
- A later entity brings the coordinator back, reading from `storage/`.
- The panel has no TypeScript checking, and Lit is updated by hand.
- Command schemas and permission handling are ours to test.
