# Nobara to CachyOS Migration

Status: CachyOS installation reported completed December 5, 2026 (Btrfs and GRUB). Arch Linux is also used for local AI inference. The original planning checklist below is retained for historical context; items are not marked verified without current evidence.

## Historical planning checklist

- [ ] Verify the complete [partition layout](../partition-layout.md) and bootloader ownership.
- [ ] Identify a backup destination outside the installation target; confirm capacity and mount point.
- [ ] Back up personal files, hidden configuration, application data, local projects, SSH/GPG material and game saves.
- [ ] Save package inventories, mount configuration, custom scripts and relevant system settings.
- [ ] Back up Mint GRUB and EFI files separately.
- [ ] Verify backups and recoverability of local-only files.
- [ ] Confirm Nobara target by UUID, drive identity and partition size.
- [ ] Verify installed CachyOS target and that unrelated OS, games and EFI partitions remain intact.
- [ ] Integrate CachyOS into existing custom GRUB and test each OS.
- [ ] Reinstall applications and selectively restore data; avoid blindly overwriting new distribution configuration.
- [ ] Reconnect game libraries and verify application, GPU and kernel configuration.

Keep sensitive backup contents local, not in this public repository.
