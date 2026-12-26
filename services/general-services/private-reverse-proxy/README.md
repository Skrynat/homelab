# Nginx Private Reverse Proxy

## Purpose

Provide a named, authenticated entry point to a self-hosted application while keeping backend routing separate. This uses Nginx in Docker, not Nginx Proxy Manager (which was an earlier plan).

## Implementation

- Debian service VM at 192.168.50.62; Docker container `nginx-private`.
- Host port bindings documented as .62:80 and .62:443.
- Nginx joins both its default network and the CouchDB Docker network (`couchdb_default`), allowing it to reach the backend internally.
- AdGuard DNS maps the private service hostname to the VM.
- TLS was configured using a wildcard certificate; actual domain and certificate/key material are omitted.

```text
Client (LAN or routed service tailnet)
  → private DNS (AdGuard)
  → Debian VM (.62), Nginx ports 80 / 443
  → shared Docker network
  → CouchDB :5984
```

## Verification record

| Check | Observation |
|---|---|
| Nginx configuration test | Passed |
| Nginx reload | Successful |
| Upstream HTTP request from Nginx to CouchDB | HTTP 401 without credentials |
| Unauthenticated request through the reverse proxy | HTTP 401 |
| AdGuard direct DNS query | Resolved the service hostname to .62 |
| Desktop and phone client access | Authentication prompt observed |

HTTP 401 demonstrates an authenticated endpoint responding, not proof of a fully isolated network, correct certificate validation on every client, or successful data synchronization. The host bindings intentionally include the VM's LAN address; Tailscale does not automatically block direct LAN traffic. CouchDB host port publication and final firewalls have not been independently rechecked.

## Remaining validation

Review Docker published ports, effective firewall rules, DNS behavior on each client and HTTPS certificate validation. Test direct LAN and remote reachability as appropriate, and document recovery before treating the service as production-ready.

See [Obsidian LiveSync](../obsidian-livesync/README.md) and [gateway](../../vpn-gateway/README.md).
