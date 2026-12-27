# Network Plan

## LAN

Subnet: `192.168.50.0/24`

Gateway: `192.168.50.1`

## Address Allocation

### Core Infrastructure

`192.168.50.2 - 192.168.50.49`

Reserved for physical infrastructure and future network equipment.

Examples:

* NAS
* Managed switches
* Access points
* Physical servers
* Network appliances

### Proxmox Hosts

`192.168.50.50 - 192.168.50.59`

Reserved for the Proxmox nodes, a.k.a. each ThinkCentre hosting PVE.

| IP            | Host             | Role                    |
| ------------- | ---------------- | ----------------------- |
| 192.168.50.50 | proxmox-01       | Proxmox VE host         |

### Proxmox Guests

`192.168.50.60 - 192.168.50.99`

Reserved for the Proxmox services hosted on the nodes.

| IP            | Host             | Role                    |
| ------------- | ---------------- | ----------------------- |
| 192.168.50.60 | minecraft-server | Minecraft LXC           |
| 192.168.50.61 | vpn-gateway      | Tailscale subnet router / DNS endpoint |
| 192.168.50.62 | general-services | Docker / service VM     |

### Dynamic client pool (DHCP)

`192.168.50.100 - 192.168.50.239`

The router remains the DHCP server. AdGuard Home provides DNS from within the vpn-gateway LXC.

Dynamic client devices.

Examples:

* Desktop workstation
* Laptop
* Phones
* Tablets
* Guest devices

### IoT and Smart Devices (planning convention)

`192.168.50.200 - 192.168.50.239`

This range is within the DHCP pool, not a separate VLAN or enforced security zone.

Examples:

* Smart plugs
* Smart speakers
* Cameras
* TVs
* Printers

### Temporary / Testing

`192.168.50.240 - 192.168.50.253`

Reserved for experiments, temporary VMs, and troubleshooting.

### Reserved

`192.168.50.254`

Reserved for future use.

## Remote Access

The VPN gateway advertises:

`192.168.50.0/24`

through Tailscale, allowing remote access to internal services without exposing them directly to the Internet.


The general-services VM has a second Tailscale node on a separate service-access tailnet. See [gateway](../services/vpn-gateway/README.md) and [DNS](../services/vpn-gateway/dns.md). Firewall and route approval checks remain pending.
