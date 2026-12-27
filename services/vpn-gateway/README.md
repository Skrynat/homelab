# VPN / Network Gateway

A dedicated Debian LXC on Proxmox VE provides Tailscale management access and hosts AdGuard Home for internal DNS. The existing guest name and repository directory are retained; a future rename to a more general gateway name is optional.

## Roles and configuration

| Item | Documented state |
|---|---|
| Gateway LAN address | 192.168.50.61 |
| Management subnet | 192.168.50.0/24 |
| Tailscale subnet routing | Previously configured |
| Exit-node capability | Management gateway; not the application tailnet |
| DNS | AdGuard Home running inside this LXC at .61; see [DNS](dns.md) |

A second Tailscale node runs on the general-services Debian VM (.62), authenticated to a separate tailnet for application access. It is not intended to act as an exit node. IP forwarding was enabled during service-route work; exact current advertised and approved routes remain to be verified. Access rules were still permissive during initial setup; do not treat tailnet separation as proof of least-privilege access.

## Design

The management gateway can stay available while an application VM is restarted. The separate service-access tailnet is intended to make it possible to reach selected services without granting the equivalent of full management access.

## Verification and remaining work

- Confirm route advertisements, approval, exit-node settings and final ACL/grants on both tailnets.
- Test service access from an authorized remote client and an ordinary LAN client.
- Restrict unnecessary LAN/host exposure independently of Tailscale.
- Document the firewall and DNS flow; keep authentication keys, account identifiers and private endpoints out of version control.

See [network plan](../../architecture/network-plan.md) and [private reverse proxy](../general-services/private-reverse-proxy/README.md).
