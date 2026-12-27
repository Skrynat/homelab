# Homelab Architecture

The ThinkCentre Tiny M910q runs Proxmox VE, isolating infrastructure and applications in Debian containers and a virtual machine. A separate desktop workstation runs local AI inference. This records the December 2026 state, not a live inventory.

| System | Type | Responsibility |
|---|---|---|
| proxmox-01 | Physical host | Virtualization |
| minecraft-server | Debian LXC | Modded Minecraft; normally stopped |
| vpn-gateway | Debian LXC | Tailscale subnet routing / management access and AdGuard Home internal DNS |
| general-services | Debian VM | Docker, Nginx, CouchDB, Motion, separate service-access Tailscale node |
| Workstation | Physical desktop | Linux experimentation and local model inference |

AdGuard Home runs inside the vpn-gateway LXC, alongside Tailscale. It is not a separate Proxmox guest.

## Access paths

- **LAN:** router DHCP plus AdGuard DNS; clients resolve internal service names to the reverse proxy.
- **Management:** gateway Tailscale node routes the homelab subnet for authorized remote administration.
- **Service access:** a separate Tailscale tailnet/node on the Debian service VM is intended to limit remote access to application services. It is not an exit node. Exact advertised/approved routes and current access policy need verification.
- **Application:** Nginx receives requests on the service VM and forwards to CouchDB over a shared Docker network.

An encrypted overlay is not itself a LAN firewall. Reachability depends on bindings, port publishing, routes and access policies. See [network plan](network-plan.md), [gateway](../services/vpn-gateway/README.md) and [reverse proxy](../services/general-services/private-reverse-proxy/README.md).

## Future AI infrastructure

Inference is currently hosted on the workstation. A networked control plane (agent, persistent memory and tools) is a planned extension, not deployed functionality. Before placing AI services on the ThinkCentre, measure spare CPU/RAM and account for existing workloads. Keep the model API and external memory independent of the model weights.
