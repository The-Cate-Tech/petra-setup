#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Integration test for helpers/petra-disk, on loop devices, inside a privileged Rocky
# Linux 10 container (docs/TESTING.md). It erases only the loop files it creates.
#   docker run --privileged -v /dev:/dev ... bash tests/rocky/test-petra-disk.sh
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
DISK="$HERE/../../petra_setup/helpers/petra-disk"
export PETRA_SETUP_TEST_LOOP=1 SUDO_UID=1000 SUDO_GID=1000
install -m 755 "$HERE/fake-udevadm" /usr/local/sbin/udevadm
pass=0; fail=0
ok()   { echo "PASS  $*"; pass=$((pass + 1)); }
bad()  { echo "FAIL  $*"; fail=$((fail + 1)); }
expect_ok()   { local what=$1; shift; if out=$("$@" 2>&1); then ok "$what"; else bad "$what"; echo "$out" | sed 's/^/      /'; fi; }
expect_stop() { local what=$1 want=$2; shift 2; if out=$("$@" 2>&1); then bad "$what (it ran)"; echo "$out" | sed 's/^/      /'; elif grep -q "$want" <<< "$out"; then ok "$what"; else bad "$what (wrong reason)"; echo "$out" | sed 's/^/      /'; fi; }

[ -e /etc/fstab ] || touch /etc/fstab
cp -a /etc/fstab /etc/fstab.before-test
work=$(mktemp -d)
for i in 0 1 2; do truncate -s 600M "$work/d$i.img"; done
L0=$(losetup -fP --show "$work/d0.img"); L1=$(losetup -fP --show "$work/d1.img"); L2=$(losetup -fP --show "$work/d2.img")
cleanup() {
    umount /mnt/pdtest-* /boot 2>/dev/null
    losetup -d "$L0" "$L1" "$L2" 2>/dev/null
    rm -rf "$work" /mnt/pdtest-*
    cp -a /etc/fstab.before-test /etc/fstab
}
trap cleanup EXIT

expect_ok   "a blank disk passes the check"           bash "$DISK" check "$L0"
# a computer whose swap is a file, not a partition (GitHub's runners are one)
mkdir -p "$work/bin" && printf '#!/bin/sh\necho /swapfile\n' > "$work/bin/swapon" && chmod +x "$work/bin/swapon"
PATH="$work/bin:$PATH" expect_ok "a swap file does not stop the check" bash "$DISK" check "$L0"
expect_stop "a made-up path is refused"                "not a disk" bash "$DISK" check /dev/nothing-here
expect_ok   "format as XFS"                            bash "$DISK" format "$L0" xfs Store
[ "$(blkid -s TYPE -o value "${L0}p1")" = xfs ] && ok "the partition holds XFS" || bad "no XFS on ${L0}p1"
[ "$(blkid -s LABEL -o value "${L0}p1")" = Store ] && ok "label written" || bad "label missing"
expect_stop "a partition is not a whole disk"          "not a whole disk" bash "$DISK" check "${L0}p1"
expect_stop "a bad label is refused"                   "not allowed" bash "$DISK" format "$L1" xfs 'a;b'
expect_stop "an unknown filesystem is refused"         "unknown filesystem" bash "$DISK" format "$L1" ntfs Win
expect_ok   "mount the new disk at boot"               bash "$DISK" mount-disk "$L0" /mnt/pdtest-store Store
grep -q " /mnt/pdtest-store xfs defaults,nofail,x-systemd.device-timeout=90s,x-gvfs-show,x-gvfs-name=Store 0 0" /etc/fstab \
    && ok "fstab line is by UUID with nofail" || { bad "fstab line"; tail -2 /etc/fstab; }
mountpoint -q /mnt/pdtest-store && ok "mounted now" || bad "not mounted"
[ "$(stat -c %u /mnt/pdtest-store)" = 1000 ] && ok "the person who ran sudo owns it" || bad "owner is $(stat -c %u /mnt/pdtest-store)"
[ -e /etc/fstab.petra-setup.bak ] && ok "fstab copy kept" || bad "no fstab copy"
expect_stop "a mounted disk is never erased"           "in use" bash "$DISK" check "$L0"
expect_stop "format refuses it too"                    "in use" bash "$DISK" format "$L0" ext4 Again
expect_stop "the same filesystem twice is refused"     "already has this filesystem" bash "$DISK" mount "$(blkid -s UUID -o value "${L0}p1")" /mnt/pdtest-twice
expect_stop "a mount point outside /mnt is refused"    "under /mnt" bash "$DISK" mount-disk "$L0" /etc Store
expect_stop "a mount point with .. is refused"         "under /mnt" bash "$DISK" mount-disk "$L0" /mnt/../etc Store
expect_stop "the system's mounts are never forgotten"  "belongs to the system" bash "$DISK" forget /home
expect_stop "forgetting what is not there"             "nothing mounted at" bash "$DISK" forget /mnt/pdtest-nope
expect_ok   "stop mounting it"                         bash "$DISK" forget /mnt/pdtest-store
grep -q pdtest-store /etc/fstab && bad "line still in fstab" || ok "line removed from fstab"
mountpoint -q /mnt/pdtest-store && bad "still mounted" || ok "unmounted"
[ -e /mnt/pdtest-store ] && bad "empty folder left" || ok "empty folder removed"
[ "$(blkid -s LABEL -o value "${L0}p1")" = Store ] && ok "the drive's filesystem is untouched" || bad "filesystem changed"
mkdir -p "$work/m" && mount "${L0}p1" "$work/m" && chown 0:0 "$work/m" && umount "$work/m"
expect_ok   "mount an existing filesystem"             bash "$DISK" mount "$(blkid -s UUID -o value "${L0}p1")" /mnt/pdtest-old Old
[ "$(stat -c %u /mnt/pdtest-old)" = 1000 ] && bad "an existing filesystem was chowned" || ok "an existing filesystem keeps its owners"
touch /mnt/pdtest-old/busy && exec 7</mnt/pdtest-old/busy
expect_stop "a drive in use is not pulled away"        "in use" bash "$DISK" forget /mnt/pdtest-old
exec 7<&-
expect_ok   "forget it once free"                      bash "$DISK" forget /mnt/pdtest-old
expect_ok   "format as ext4"                           bash "$DISK" format "$L1" ext4 Ext
expect_ok   "mount ext4"                               bash "$DISK" mount-disk "$L1" /mnt/pdtest-ext Ext
grep -q " /mnt/pdtest-ext ext4 .* 0 2$" /etc/fstab && ok "ext4 gets fsck pass 2" || bad "ext4 pass"
expect_ok   "forget ext4"                              bash "$DISK" forget /mnt/pdtest-ext
if command -v mkfs.exfat >/dev/null; then
    expect_ok "format as exFAT"                        bash "$DISK" format "$L1" exfat Share
    [ "$(blkid -s TYPE -o value "${L1}p1")" = exfat ] && ok "exFAT made" || bad "no exFAT"
    parted -s "$L1" print | grep msftdata >/dev/null && ok "exFAT partition typed for Windows" || bad "no msftdata flag"
fi
# the system disk: put loop2 under /boot, which makes it a system disk
expect_ok   "format a disk to play the system disk"    bash "$DISK" format "$L2" xfs Boot
mkdir -p /boot && mount "${L2}p1" /boot
expect_stop "the system disk is never erased"          "holds the running system" bash "$DISK" check "$L2"
umount /boot
pvcreate -q -ff -y "${L2}p1" >/dev/null 2>&1
expect_stop "an LVM member is never erased"            "storage pool" bash "$DISK" check "$L2"
pvremove -q -y "${L2}p1" >/dev/null 2>&1
expect_stop "a pool needs two drives"                  "usage" bash "$DISK" pool-create p span xfs "$L1"
expect_stop "a mirror is exactly two"                  "exactly two" bash "$DISK" pool-create p mirror xfs "$L0" "$L1" "$L2"
expect_stop "a drive picked twice"                     "picked twice" bash "$DISK" pool-create p span xfs "$L1" "$L1"
expect_stop "a bad pool name"                          "not allowed" bash "$DISK" pool-create 'P;x' span xfs "$L0" "$L1"
expect_stop "grow-root on a non-LVM root"              "" bash "$DISK" grow-root all
cmp -s /etc/fstab /etc/fstab.before-test && ok "fstab is back as it was" || { bad "fstab changed"; diff /etc/fstab.before-test /etc/fstab; }
echo; echo "petra-disk: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
