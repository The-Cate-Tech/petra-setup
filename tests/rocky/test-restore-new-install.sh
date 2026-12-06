#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Integration test for `petra-restore-point restore --new-install` (D-81) inside a
# privileged Rocky Linux 10 container (docs/TESTING.md).
#
# The old system is a minimal Rocky 10 installed with dnf --installroot, with the two
# newest kernels in the repositories; its restore point is laid out as the tool makes
# them. The "fresh install on a replacement drive" is three loop images (EFI, /boot, /)
# carrying a different machine id, new UUIDs, a new kernel command line, LVM devices
# file and boot loader, and a kernel newer than the restore point's, which is the case
# that would leave an unbootable default entry if it were handled wrongly.
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
RP="$HERE/../../petra_setup/helpers/petra-restore-point"
pass=0; fail=0
ok()  { echo "PASS  $*"; pass=$((pass + 1)); }
bad() { echo "FAIL  $*"; fail=$((fail + 1)); }
check() { local w=$1; shift; if "$@" >/dev/null 2>&1; then ok "$w"; else bad "$w"; fi; }
expect_ok()   { local w=$1; shift; if out=$("$@" 2>&1); then ok "$w"; else bad "$w"; echo "$out" | sed 's/^/      /'; fi; }
expect_stop() { local w=$1 want=$2; shift 2; if out=$("$@" 2>&1); then bad "$w (it ran)"; elif grep -q "$want" <<< "$out"; then ok "$w"; else bad "$w (wrong reason)"; echo "$out" | sed 's/^/      /'; fi; }

dnf -q -y install rsync xfsprogs e2fsprogs lvm2 util-linux >/dev/null 2>&1
W=$(mktemp -d /var/tmp/rpni.XXXXXX)
LOOPS=()
cleanup() {
    for d in run sys proc dev; do umount -R "$W/sysroot/$d" 2>/dev/null; done
    umount -R "$W/sysroot" "$W/data" 2>/dev/null
    for l in "${LOOPS[@]}"; do losetup -d "$l" 2>/dev/null; done
    rm -rf "$W"
}
[ -n "${PETRA_TEST_KEEP:-}" ] || trap cleanup EXIT    # PETRA_TEST_KEEP=1 leaves it all to look at
loop() { truncate -s "$2" "$W/$1.img"; local l; l=$(losetup -f --show "$W/$1.img"); LOOPS+=("$l"); echo "$l"; }

# --- the old system: minimal Rocky 10 with the two newest kernels --------------------
mapfile -t ALL < <(dnf -q list --showduplicates kernel-core 2>/dev/null \
                   | awk '$1 ~ /^kernel-core/ {print $2}' | sort -uV)
[ "${#ALL[@]}" -ge 2 ] || { echo "need two kernel-core versions in the repositories"; exit 1; }
base=${PETRA_TEST_BASE:-$W/base}        # a base made earlier can be reused, to save time
if [ ! -d "$base/usr/lib/modules" ]; then
    # The newest pair, or the pair before it: a kernel released minutes ago can be listed
    # by one mirror and missing from the next.
    for n in 0 1 2; do
        i=$(( ${#ALL[@]} - 2 - n ))
        [ "$i" -ge 0 ] || break
        KV=("${ALL[$i]}" "${ALL[$((i + 1))]}")
        echo "Installing a minimal Rocky 10 with kernels ${KV[*]} (a few minutes)"
        rm -rf "$base"
        if dnf -q -y --installroot="$base" --releasever=10 --setopt=install_weak_deps=False \
            install "kernel-core-${KV[0]}" "kernel-core-${KV[1]}" dracut grubby grub2-tools \
            systemd systemd-udev rocky-release coreutils bash util-linux xfsprogs lvm2 rsync \
            kmod >"$W/dnf.log" 2>&1; then break; fi
        tail -3 "$W/dnf.log"
    done
    [ -d "$base/usr/lib/modules" ] || { echo "could not install a minimal Rocky"; exit 1; }
fi
mapfile -t KV < <(ls "$base/usr/lib/modules" | sort -V)
K1="${KV[0]}" K2="${KV[1]}"
OLD_MID=$(cat "$base/etc/machine-id")
NEW_MID=0123456789abcdef0123456789abcdef
NEWK=6.99.0-1.petratest.x86_64           # the fresh install's kernel, newer than both

# drives that are still connected: a data drive and an LVM disk
DATA=$(loop data 512M); mkfs.xfs -q "$DATA"; DATA_UUID=$(blkid -s UUID -o value "$DATA")
PV=$(loop pv 64M); pvcreate -q -y --devicesfile "" "$PV" >/dev/null
PV_ID=$(pvs --devicesfile "" --noheadings -o pv_uuid "$PV" | tr -d ' -')

# --- its restore point, laid out as `create` lays it out -----------------------------
snap="$W/rp/petra-restore-points/$OLD_MID/2026-12-01_03-00-00"
mkdir -p "$snap"/{root,boot,efi/EFI/rocky}
rsync -aAXH --exclude='/boot/*' "$base/" "$snap/root/"
rsync -aAXH "$base/boot/" "$snap/boot/"
cat > "$snap/root/etc/fstab" <<EOF
UUID=11111111-1111-1111-1111-111111111111 /          xfs  defaults        0 0
UUID=22222222-2222-2222-2222-222222222222 /boot      xfs  defaults        0 0
UUID=3333-3333                            /boot/efi  vfat umask=0077      0 2
/dev/mapper/rl-swap                       none       swap defaults        0 0
UUID=$DATA_UUID /mnt/data  xfs  defaults,nofail 0 0
UUID=99999999-9999-9999-9999-999999999999 /mnt/gone  xfs  defaults,nofail 0 0
UUID=44444444-4444-4444-4444-444444444444 /srv       xfs  defaults        0 0
EOF
mkdir -p "$snap/root/etc/kernel" "$snap/root/etc/default" "$snap/root/etc/lvm/devices"
echo "root=UUID=11111111-1111-1111-1111-111111111111 ro rd.lvm.lv=rl/root rd.lvm.lv=rl/swap resume=/dev/mapper/rl-swap crashkernel=2G-64G:256M rhgb quiet rd.driver.blacklist=nouveau nvidia-drm.modeset=1" \
    > "$snap/root/etc/kernel/cmdline"
printf 'GRUB_TIMEOUT=5\nGRUB_CMDLINE_LINUX="old"\nGRUB_ENABLE_BLSCFG=true\n' > "$snap/root/etc/default/grub"
echo "luks-old UUID=aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa none discard" > "$snap/root/etc/crypttab"
printf 'VERSION=1.1.3\nIDTYPE=sys_wwid IDNAME=old-system-disk DEVNAME=/dev/sda3 PVID=OLDSYSTEMPVIDOLDSYSTEMPVIDOLDSYS PART=3\nIDTYPE=devname IDNAME=%s DEVNAME=%s PVID=%s\n' \
    "$PV" "$PV" "$PV_ID" > "$snap/root/etc/lvm/devices/system.devices"
echo "from the old system" > "$snap/root/etc/petra-old-only"
echo "old shim" > "$snap/efi/EFI/rocky/shimx64.efi"
printf 'name=2026-12-01_03-00-00\nkind=manual\ninclude=system\nparts=root boot efi \narch=%s\nroot_uuid=11111111-1111-1111-1111-111111111111\n' \
    "$(uname -m)" > "$snap/info"

# --- the fresh install on the replacement drive ----------------------------------------
# A real EFI partition is FAT; the test container's kernel may have no vfat, and only
# the files on it matter here, so ext4 stands in.
ESP=$(loop esp 64M); mkfs.ext4 -q "$ESP"
BOOT=$(loop boot 512M); mkfs.xfs -q "$BOOT"
ROOT=$(loop root 6G); mkfs.xfs -q "$ROOT"
ROOT_UUID=$(blkid -s UUID -o value "$ROOT") BOOT_UUID=$(blkid -s UUID -o value "$BOOT")
ESP_UUID=$(blkid -s UUID -o value "$ESP")
S="$W/sysroot"
mkdir -p "$S" && mount "$ROOT" "$S" && mkdir -p "$S/boot" && mount "$BOOT" "$S/boot" \
    && mkdir -p "$S/boot/efi" && mount "$ESP" "$S/boot/efi"
mkdir -p "$S"/etc/{kernel,default,lvm/devices} "$S/usr/lib/modules/$NEWK" "$S/boot/loader/entries" \
         "$S/boot/grub2" "$S/boot/efi/EFI/rocky" "$S/var"
ln -s usr/lib "$S/lib"
cp "$base/etc/os-release" "$S/etc/os-release"
echo "$NEW_MID" > "$S/etc/machine-id"
NEW_CMD="root=UUID=$ROOT_UUID ro rd.lvm.lv=rlnew/root crashkernel=2G-64G:256M rhgb quiet"
echo "$NEW_CMD" > "$S/etc/kernel/cmdline"
cat > "$S/etc/fstab" <<EOF
UUID=$ROOT_UUID /         xfs  defaults   0 0
UUID=$BOOT_UUID /boot     xfs  defaults   0 0
UUID=$ESP_UUID  /boot/efi vfat umask=0077 0 2
/dev/mapper/rlnew-swap none swap defaults 0 0
UUID=$ROOT_UUID /srv xfs defaults 0 0
EOF
printf 'GRUB_TIMEOUT=5\nGRUB_CMDLINE_LINUX="crashkernel=2G-64G:256M rd.lvm.lv=rlnew/root rhgb quiet"\nGRUB_ENABLE_BLSCFG=true\n' > "$S/etc/default/grub"
echo "luks-new UUID=$ROOT_UUID none discard" > "$S/etc/crypttab"
printf 'VERSION=1.1.1\nIDTYPE=devname IDNAME=/dev/vda3 DEVNAME=/dev/vda3 PVID=NEWSYSTEMPVIDNEWSYSTEMPVIDNEWSYS PART=3\n' > "$S/etc/lvm/devices/system.devices"
echo "only on the fresh install" > "$S/etc/new-install-only"
mkdir -p "$snap/root/boot/grub2" && echo "the OLD grub.cfg" > "$snap/root/boot/grub2/grub.cfg"   # /boot on / before
echo "fake kernel" > "$S/usr/lib/modules/$NEWK/vmlinuz"
for f in "vmlinuz-$NEWK" "initramfs-$NEWK.img" "System.map-$NEWK" "config-$NEWK" ".vmlinuz-$NEWK.hmac" \
         "vmlinuz-0-rescue-$NEW_MID" "initramfs-0-rescue-$NEW_MID.img"; do echo x > "$S/boot/$f"; done
printf 'title Fresh\nversion %s\nlinux /vmlinuz-%s\ninitrd /initramfs-%s.img\noptions %s\n' \
    "$NEWK" "$NEWK" "$NEWK" "$NEW_CMD" > "$S/boot/loader/entries/$NEW_MID-$NEWK.conf"
printf 'title Rescue\nversion 0-rescue-%s\nlinux /vmlinuz-0-rescue-%s\noptions %s\n' \
    "$NEW_MID" "$NEW_MID" "$NEW_CMD" > "$S/boot/loader/entries/$NEW_MID-0-rescue.conf"
echo "the new install's grub.cfg" > "$S/boot/grub2/grub.cfg"
cp "$base/boot/grub2/grubenv" "$S/boot/grub2/grubenv"
printf 'search --no-floppy --fs-uuid --set=dev %s\nset prefix=($dev)/grub2\nconfigfile $prefix/grub.cfg\n' \
    "$BOOT_UUID" > "$S/boot/efi/EFI/rocky/grub.cfg"
echo "new shim" > "$S/boot/efi/EFI/rocky/shimx64.efi"
stub_sum=$(sha256sum < "$S/boot/efi/EFI/rocky/grub.cfg")

# --- the checks ------------------------------------------------------------------------
expect_stop "a plain restore onto other disks is refused, and says what to add" "Add --new-install" \
    bash "$RP" restore --from "$snap" --to "$S"
cp "$S/etc/os-release" "$W/os-release"
sed -i 's/^VERSION_ID=.*/VERSION_ID="9.6"/' "$S/etc/os-release"
expect_stop "a different major version is refused"  "same major version" \
    bash "$RP" restore --from "$snap" --to "$S" --new-install
cp "$W/os-release" "$S/etc/os-release"
umount "$S/boot/efi"
[ -d /sys/firmware/efi ] && expect_stop "an unmounted EFI partition is refused on a UEFI machine" "EFI partition" \
    bash "$RP" restore --from "$snap" --to "$S" --new-install
mount "$ESP" "$S/boot/efi"

expect_ok "restore onto the fresh install" bash "$RP" restore --from "$snap" --to "$S" --new-install
echo "$out" > "$W/restore.log"
echo "$out" | sed 's/^/      /' | grep -E "kept|LVM|rebuilding|Done" || true

# the restore point's system
check "restored files are back"                       grep -qx "from the old system" "$S/etc/petra-old-only"
check "files only on the fresh install are gone"      test ! -e "$S/etc/new-install-only"
check "the old machine id is back"                    grep -qx "$OLD_MID" "$S/etc/machine-id"
check "both restored kernels' modules are there"      test -e "$S/usr/lib/modules/$K1/vmlinuz" -a -e "$S/usr/lib/modules/$K2/vmlinuz"
# the fresh install's disks
check "fstab keeps the new root"                      grep -q "^UUID=$ROOT_UUID /  " "$S/etc/fstab"
check "fstab keeps the new swap"                      grep -q "^/dev/mapper/rlnew-swap" "$S/etc/fstab"
check "fstab has no old system line"                  bash -c "! grep -qE '^UUID=(1111|2222|3333)|^/dev/mapper/rl-swap' '$S/etc/fstab'"
check "a connected data drive is carried over"        grep -q "^UUID=$DATA_UUID /mnt/data" "$S/etc/fstab"
check "a missing drive is carried over commented"     grep -q "^# not connected when restored: UUID=9999" "$S/etc/fstab"
check "a mount point the install uses stays its own"  grep -q "^# /srv is mounted by this install already: UUID=4444" "$S/etc/fstab"
check "crypttab keeps the new line"                   grep -q "^luks-new " "$S/etc/crypttab"
check "crypttab comments out a missing old one"       grep -q "^# not connected when restored: luks-old" "$S/etc/crypttab"
check "crypttab stays root-only"                      test "$(stat -c %a "$S/etc/crypttab")" = 600
check "LVM devices file keeps the new system disk"    grep -q "PVID=NEWSYSTEMPVID" "$S/etc/lvm/devices/system.devices"
check "LVM devices file gains the connected old disk" grep -q "PVID=$PV_ID" "$S/etc/lvm/devices/system.devices"
check "LVM devices file leaves out the old system disk" bash -c "! grep -q OLDSYSTEMPVID '$S/etc/lvm/devices/system.devices'"
# the kernel command line
cmd=$(cat "$S/etc/kernel/cmdline")
check "command line starts with the new install's"    test "${cmd#"$NEW_CMD"}" != "$cmd"
check "driver settings are carried over"              grep -q "rd.driver.blacklist=nouveau nvidia-drm.modeset=1" <<< "$cmd"
check "old disk arguments are not"                    bash -c "! grep -qE 'UUID=1111|rl/root|rl/swap|resume=' <<< '$cmd'"
check "GRUB defaults gain the carried arguments only" grep -qx 'GRUB_CMDLINE_LINUX="crashkernel=2G-64G:256M rd.lvm.lv=rlnew/root rhgb quiet rd.driver.blacklist=nouveau nvidia-drm.modeset=1"' "$S/etc/default/grub"
# the boot entries
for k in "$K1" "$K2"; do
    e="$S/boot/loader/entries/$OLD_MID-$k.conf"
    check "a boot entry for $k"                       test -s "$e"
    check "  with the new root and carried arguments" grep -q "^options .*root=UUID=$ROOT_UUID.*nvidia-drm.modeset=1" "$e"
    check "  found on the separate /boot partition"   grep -qx "linux /vmlinuz-$k" "$e"
    check "  and its kernel and a fresh initramfs"    test -s "$S/boot/vmlinuz-$k" -a -s "$S/boot/initramfs-$k.img"
done
check "the fresh install's entries are gone"          bash -c "! ls '$S/boot/loader/entries/' | grep -q '$NEW_MID'"
check "its kernel's files are gone"                   bash -c "! ls -a '$S/boot' | grep -q '$NEWK'"
check "its rescue kernel is gone"                     bash -c "! ls '$S/boot' | grep -q 'rescue-$NEW_MID'"
check "exactly those two entries remain"              test "$(ls "$S/boot/loader/entries" | tr '\n' ' ')" = "$OLD_MID-$K1.conf $OLD_MID-$K2.conf "
check "the newest restored kernel is the default"     grep -q "saved_entry=$OLD_MID-$K2" "$S/boot/grub2/grubenv"
# the boot loader
check "the new install's boot loader is untouched"    test "$(sha256sum < "$S/boot/efi/EFI/rocky/grub.cfg")" = "$stub_sum"
check "  its shim too"                                grep -qx "new shim" "$S/boot/efi/EFI/rocky/shimx64.efi"
check "  and its grub.cfg"                            grep -qx "the new install's grub.cfg" "$S/boot/grub2/grub.cfg"
check "SELinux relabels at the first start"           test -e "$S/.autorelabel"
check "nothing is left mounted inside the system"     test "$(findmnt -R -n -o TARGET "$S" | wc -l)" = 3
check "the initramfs can mount the new root (xfs)"    bash -c "chroot '$S' lsinitrd '/boot/initramfs-$K2.img' | grep -q '/xfs.ko'"

echo
echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
