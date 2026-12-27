# Internal DNS — AdGuard Home

AdGuard Home runs inside the vpn-gateway Debian LXC alongside Tailscale and provides DNS filtering and internal hostname resolution. The LAN router remains responsible for DHCP; the client pool is .100–.239. DNS is not a substitute for routing or access control.

## Documented flow

```text
Client → AdGuard Home (.61) → private DNS rewrite → Nginx (.62) → service
```

The private Obsidian service hostname resolves to the Debian service VM. The actual private domain is omitted; the following is a sanitized example.

```bash
dig @192.168.50.61 obsidian.lab.example +short
# expected result: 192.168.50.62, when the example rewrite is configured
```

The real rewrite was checked with a direct DNS query and returned .62. Desktop and phone applications subsequently reached the authenticated reverse proxy endpoint. An initial Debian resolver override pointed at an external DNS provider; final resolver configuration has not been independently verified.

## Next checks

- Confirm LAN and remote client DNS selection, including after reconnects.
- Verify intended DNS and routing for each tailnet.
- Document DNS backup/restore and firewall/access-policy checks.

See [private reverse proxy](../general-services/private-reverse-proxy/README.md).
