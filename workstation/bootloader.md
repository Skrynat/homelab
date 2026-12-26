# Bootloader

## Historical design

The November 2026 migration plan was to preserve the Mint-managed custom GRUB menu during the Nobara-to-CachyOS migration. CachyOS was subsequently installed in December; the current EFI boot order, loader ownership and cross-OS boot validation have not been independently rechecked.

## Verification

```bash
sudo efibootmgr -v
findmnt /boot
findmnt /boot/efi
lsblk -f
```

Back up GRUB configuration, custom menu entries and EFI contents locally. Identify each loader and verify UUIDs against the live inventory before any destructive operation. Do not assume the historical partition layout or plan is still current.
