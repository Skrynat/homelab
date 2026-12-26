# Obsidian LiveSync / CouchDB

## Objective

Self-host synchronization of an Obsidian vault across supported clients while retaining control over data storage. Future AI knowledge retrieval is a separate use case; this sync service is not itself an AI memory system.

## Implemented

- CouchDB container on the Debian Docker VM.
- Nginx routes a private hostname to CouchDB over a shared Docker network.
- AdGuard provides internal hostname resolution.
- Separate Tailscale access for remote service clients.
- LiveSync client-side encryption configured; encrypted sync and access were reported tested on desktop and Android, including remote cellular access.

The reverse proxy and unauthenticated upstream returned HTTP 401 as expected. This indicates authentication was required; it does not prove that every vault document synchronized correctly or that backups can be restored.

## Remaining validation

- Confirm bidirectional create/edit/delete propagation and conflict handling on the intended devices.
- Verify encrypted storage and recovery using a disposable test vault.
- Establish backup and restore procedures, including separate secure handling of encryption material.
- Verify final access restrictions and document service dependencies.

## Future AI integration

Obsidian is intended to hold curated structured notes and infrastructure documentation. Hindsight is being evaluated for conversational memory. Retrieval, provenance, conflict resolution and permissions need to be designed and tested before any personal data import. Neither AI integration nor historical conversation ingestion is claimed complete.

See [reverse proxy](../private-reverse-proxy/README.md) and [local AI](../../../workstation/local-ai/README.md).
