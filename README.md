# Personal Homelab — Linux, Networking & Virtualization

A self-hosted infrastructure lab for Linux administration, networking, virtualization, service deployment and local AI experimentation. This repository documents the implementation, validation, troubleshooting and design decisions behind the lab.

**Last documented update:** December 26, 2026.

## Architecture

```text
LAN / internet gateway (router, DHCP)
│
├── ThinkCentre Tiny M910q — Proxmox VE
│   ├── Debian LXC — Minecraft (normally stopped)
│   ├── Debian LXC — network gateway
│   │   ├── Tailscale — management access / subnet routing
│   │   └── AdGuard Home — internal DNS
│   └── Debian VM — general services
│       ├── Docker: Nginx private reverse proxy
│       ├── Docker: CouchDB / Obsidian LiveSync
│       ├── Tailscale: separate service-access tailnet
│       └── Motion surveillance
│
└── Desktop workstation — Linux / local AI
    ├── Intel Core i5-14600KF, 32 GB DDR5
    ├── AMD Radeon RX 7600 (8 GB VRAM)
    └── llama.cpp / Vulkan inference and benchmarking
```

## Documentation

| Area | Status / evidence |
|---|---|
| [Architecture](architecture/README.md) | Workload separation and network access design |
| [Network plan](architecture/network-plan.md) | Address allocation, DNS and DHCP responsibilities |
| [Gateway](services/vpn-gateway/README.md) | Tailscale subnet routing; separate service-access tailnet |
| [AdGuard Home](services/vpn-gateway/dns.md) | Internal DNS in the gateway LXC; resolution validated |
| [General services](services/general-services/README.md) | Debian VM and Docker workloads |
| [Nginx reverse proxy](services/general-services/private-reverse-proxy/README.md) | Internal domain routing and authenticated backend response validated |
| [Obsidian LiveSync](services/general-services/obsidian-livesync/README.md) | CouchDB integration; further sync/recovery validation planned |
| [Motion surveillance](services/general-services/motion-surveillance/README.md) | Previously deployed; current runtime state not rechecked |
| [Minecraft](services/minecraft-server/README.md) | Deployed, normally stopped; 10 GB RAM allocation |
| [Workstation](workstation/README.md) | Hardware, storage and Linux migration |
| [Local AI benchmarks](workstation/local-ai/README.md) | 473 runs, seven models, complete measured dataset |
| [Troubleshooting](troubleshooting/README.md) | Investigation and service-specific cases |

## Design principles

- Separate infrastructure and application workloads so maintenance can be scoped.
- Validate changes using observable evidence rather than assuming connectivity or security.
- Keep private services distinct from public-facing infrastructure.
- Prefer reproducible measurements before selecting hardware or inference settings.
- Document planned work explicitly; do not present experiments as production capabilities.

## Next steps

- Finish Obsidian sync/recovery validation and document backups.
- Review tailnet access policy, firewall rules and service reachability.
- Evaluate persistent AI memory (Hindsight), agent orchestration and tool integration; the inference workstation and infrastructure host remain separate roles.
- Implement monitoring, service backups and disaster-recovery exercises.

## Public documentation

Examples omit credentials, keys, public endpoints, personal conversations and unique machine identifiers. The original network plan already uses private RFC1918 addresses; these are retained for consistency. Full configuration backups and raw diagnostic archives belong in private storage.
