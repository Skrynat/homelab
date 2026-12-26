# General Services

A Debian VM on Proxmox hosts application workloads. Docker networks separate service connectivity from host networking.

| Service | Status |
|---|---|
| [Nginx private reverse proxy](private-reverse-proxy/README.md) | Deployed; authenticated upstream and private DNS path tested |
| [Obsidian LiveSync / CouchDB](obsidian-livesync/README.md) | Deployed; end-to-end sync and recovery checks remaining |
| [Motion Surveillance](motion-surveillance/README.md) | Previously deployed; current runtime state not rechecked |
| Tailscale service-access node | Configured on a separate tailnet; access-policy verification remaining |

See [architecture](../../architecture/README.md) for network boundaries and [gateway](../vpn-gateway/README.md) for remote access.
