# Hardware

Documented workstation configuration as of December 2026. CPU, RAM and GPU are corroborated by the local AI benchmark inventory; other components are owner-reported rather than newly inspected.

| Component | Model / specification |
|---|---|
| CPU | Intel Core i5-14600KF (6 P-cores, 8 E-cores, 20 logical CPUs) |
| Motherboard | MSI MAG Z790 Tomahawk WiFi |
| RAM | 32 GB DDR5-6400 (rated speed; current operating speed not verified here) |
| GPU | AMD Radeon RX 7600, 8 GB VRAM |
| Storage | See [partition layout](partition-layout.md); historical snapshot |
| Power supply | Seasonic Focus 650 W |
| Cooling | Noctua NH-D15 G2 |
| Display | BenQ 27-inch, 1440p, 165 Hz |

## Discovery

```bash
lscpu
free -h
lspci -nn
lsblk -d -o NAME,MODEL,SIZE,TRAN
```

Review output before publishing; omit serial numbers and identifiers. See [AI benchmark results](local-ai/README.md) for measured inference performance.
