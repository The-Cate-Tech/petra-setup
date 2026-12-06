#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# The whole of `petra-home-move finish` on real LVM volumes, inside a privileged Rocky
# Linux 10 container whose host has device-mapper (GitHub's runners do, after
# `modprobe dm_mod`; docs/TESTING.md). Without device-mapper it says SKIP and passes.
#
# A volume group on a loop disk plays the system drive: a "root" volume holding an
# /etc/fstab and a machine id, and a "home" volume full of awkward files (hard links,
# symbolic links, ACLs, extended attributes, odd names, other owners). The plan and the
# first copy are made the way `prepare` makes them, since `prepare` reads the running
# system's own / and /home. Then `finish` runs as it would from the live USB.
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
HM="$HERE/../../petra_setup/helpers/petra-home-move"
pass=0; fail=0
ok()  { echo "PASS  $*"; pass=$((pass + 1)); }
bad() { echo "FAIL  $*"; fail=$((fail + 1)); }
check() { local w=$1; shift; if "$@" >/dev/null 2>&1; then ok "$w"; else bad "$w"; fi; }
expect_stop() { local w=$1 want=$2; shift 2; if out=$("$@" 2>&1); then bad "$w (it ran)"; elif grep -q "$want" <<< "$out" && ! grep -q "unexpectedly" <<< "$out"; then ok "$w"; else bad "$w (wrong reason)"; echo "$out" | sed 's/^/      /'; fi; }

dnf -q -y install rsync xfsprogs lvm2 util-linux acl attr >/dev/null 2>&1
if ! dmsetup version >/dev/null 2>&1 || ! dmsetup ls >/dev/null 2>&1; then
    # CI sets PETRA_TEST_NEED_DM=1, so a runner without device-mapper fails instead
    echo "SKIP  no device-mapper here: the full move runs in CI (docs/TESTING.md)"
    [ "${PETRA_TEST_NEED_DM:-}" != 1 ] || exit 1
    exit 0
fi
# No udev inside the container: let LVM make its own device nodes and not wait for udev
export DM_DISABLE_UDEV=1
VG=petrahm$$
W=$(mktemp -d /var/tmp/hml.XXXXXX)
LOOPS=()
made_live=0
cleanup() {
    for m in /mnt/petra-sysroot/home /mnt/petra-sysroot /mnt/petra-oldhome "$W/root" "$W/home" "$W/copydrive" "$W/inside"; do
        umount "$m" 2>/dev/null
    done
    vgremove -y --devicesfile "" "$VG" >/dev/null 2>&1
    for l in "${LOOPS[@]}"; do losetup -d "$l" 2>/dev/null; done
    [ "$made_live" = 0 ] || rmdir /run/initramfs/live /run/initramfs 2>/dev/null
    rm -rf "$W"
}
trap cleanup EXIT
loop() { truncate -s "$2" "$W/$1.img"; local l; l=$(losetup -f --show "$W/$1.img"); LOOPS+=("$l"); echo "$l"; }
L() { "$@" --devicesfile ""; }      # every LVM command here sees every disk, as on the live USB

PV=$(loop pv 5G)
L pvcreate -qy "$PV" >/dev/null && L vgcreate -q "$VG" "$PV" >/dev/null
L lvcreate -qy -Wy -Zy -L 1G -n root "$VG" >/dev/null
L lvcreate -qy -Wy -Zy -L 3584M -n home "$VG" >/dev/null     # leaves ~0.5 GiB free, as some layouts do
mkfs.xfs -q "/dev/$VG/root"; mkfs.xfs -q "/dev/$VG/home"
ROOT_UUID=$(blkid -s UUID -o value "/dev/$VG/root") HOME_UUID=$(blkid -s UUID -o value "/dev/$VG/home")
mkdir -p "$W/root" "$W/home" "$W/copydrive"
mount "/dev/$VG/root" "$W/root" && mount "/dev/$VG/home" "$W/home"
mkdir -p "$W/root/etc" "$W/root/home"
echo 0123456789abcdef0123456789abcdef > "$W/root/etc/machine-id"
cat > "$W/root/etc/fstab" <<EOF
# a comment that must survive
UUID=$ROOT_UUID /     xfs defaults 0 0
UUID=$HOME_UUID /home xfs defaults 0 0
/dev/mapper/rl-swap none swap defaults 0 0
EOF
# awkward files in /home
useradd -M -u 4242 hmtester 2>/dev/null || true
mkdir -p "$W/home/dennis/Documents" "$W/home/hmtester/.config"
for i in $(seq 1 200); do echo "file $i" > "$W/home/dennis/Documents/f$i.txt"; done
echo "a space and ü" > "$W/home/dennis/Documents/name with spaces ü.txt"
ln "$W/home/dennis/Documents/f1.txt" "$W/home/dennis/hardlink.txt"
ln -s Documents/f2.txt "$W/home/dennis/symlink.txt"
setfacl -m u:4242:r "$W/home/dennis/Documents/f3.txt"
setfattr -n user.petra -v kept "$W/home/dennis/Documents/f4.txt"
echo secret > "$W/home/hmtester/.config/token" && chown -R 4242:4242 "$W/home/hmtester" && chmod 600 "$W/home/hmtester/.config/token"
head -c 50M /dev/urandom > "$W/home/dennis/big.bin"
(cd "$W/home" && find . -type f -exec sha256sum {} + | sort -k2) > "$W/sums.before"
COPY=$(loop copy 1G); mkfs.xfs -q "$COPY"; mount "$COPY" "$W/copydrive"
D="$W/copydrive/petra-home-move"
mkdir -p "$D"
rsync -aAXH --numeric-ids "$W/home/" "$D/home-copy/"            # what prepare copies
echo "added after the first copy" > "$W/home/dennis/later.txt"  # finish must pick it up
(cd "$W/home" && find . -type f -exec sha256sum {} + | sort -k2) > "$W/sums.before"
cp "$HM" "$D/petra-home-move"
printf 'vg=%s\nroot_lv=root\nhome_lv=home\nroot_fs=xfs\nhome_fs=xfs\nroot_uuid=%s\nhome_uuid=%s\nnew_root_gib=2\nmachine_id=0123456789abcdef0123456789abcdef\n' \
    "$VG" "$ROOT_UUID" "$HOME_UUID" > "$D/plan"
umount "$W/root" "$W/home"
mkdir -p /run/initramfs/live && made_live=1
# `finish` reads MOVE from the terminal; `script` gives it one
answer() { printf '%s\n' "$1" | script -qec "bash '$D/petra-home-move' finish" /dev/null; }

# --- refusals that change nothing ---------------------------------------------------------
mount "/dev/$VG/home" "$W/home"
expect_stop "a mounted volume of the group stops it"  "is mounted"       bash "$D/petra-home-move" finish
umount "$W/home"
sed -i 's/^machine_id=.*/machine_id=ffffffffffffffffffffffffffffffff/' "$D/plan"
expect_stop "another machine id stops it"             "another machine id" bash "$D/petra-home-move" finish
sed -i 's/^machine_id=.*/machine_id=0123456789abcdef0123456789abcdef/' "$D/plan"
L lvcreate -qy -Wy -Zy -L 320M -n inside "$VG" >/dev/null && mkfs.xfs -q "/dev/$VG/inside"   # XFS needs 300 MB
mkdir -p "$W/inside" && mount "/dev/$VG/inside" "$W/inside" && mkdir -p "$W/inside/petra-home-move"
cp -a "$D/." "$W/inside/petra-home-move/" 2>/dev/null
expect_stop "a copy inside the same volume group is refused" "part of the system's volume group" bash "$W/inside/petra-home-move/petra-home-move" finish
umount "$W/inside"; L lvremove -qy "$VG/inside" >/dev/null
out=$(bash "$D/petra-home-move" finish --dry-run 2>&1); rc=$?
[ "$rc" = 0 ] && grep -q "Dry run: would remove" <<< "$out" && ok "the dry run says what it would do" || { bad "dry run"; echo "$out" | sed 's/^/      /'; }
out=$(answer move 2>&1); rc=$?
[ "$rc" != 0 ] && grep -q "did not type MOVE" <<< "$out" && ok "anything but MOVE stops it" || { bad "lower-case move"; echo "$out" | sed 's/^/      /'; }
check "after both, /home is untouched"                test "$(blkid -s UUID -o value "/dev/$VG/home")" = "$HOME_UUID"
check "and / has its old size"                         test "$(L lvs --noheadings --units g --nosuffix -o lv_size "$VG/root" | tr -d ' ')" = "1.00"

# --- the move ------------------------------------------------------------------------------
out=$(answer MOVE 2>&1); rc=$?
[ "$rc" = 0 ] && ok "finish, typing MOVE" || { bad "finish"; echo "$out" | sed 's/^/      /'; }
check "/ is now 2 GiB"                                 test "$(L lvs --noheadings --units g --nosuffix -o lv_size "$VG/root" | tr -d ' ')" = "2.00"
NEW_HOME=$(blkid -s UUID -o value "/dev/$VG/home")
check "/home is a new volume"                          test -n "$NEW_HOME" -a "$NEW_HOME" != "$HOME_UUID"
check "  marked as made by this"                       bash -c "lvs --devicesfile '' --noheadings -o lv_tags $VG/home | grep -qw petra_home_move"
check "  with the rest of the space"                   test "$(L vgs --noheadings --units m --nosuffix -o vg_free "$VG" | tr -d ' ' | cut -d. -f1)" -lt 8
mount "/dev/$VG/root" "$W/root" && mount "/dev/$VG/home" "$W/home"
check "the root filesystem grew with its volume"       test "$(df -BM --output=size "$W/root" | tail -n 1 | tr -dc 0-9)" -gt 1900
check "fstab points /home at the new volume"           grep -q "^UUID=$NEW_HOME /home xfs defaults 0 0$" "$W/root/etc/fstab"
check "  and keeps everything else"                    bash -c "grep -q '^# a comment that must survive$' '$W/root/etc/fstab' && grep -q '^UUID=$ROOT_UUID /     xfs' '$W/root/etc/fstab' && grep -q '^/dev/mapper/rl-swap' '$W/root/etc/fstab'"
check "  with the old one kept beside it"              grep -q "UUID=$HOME_UUID /home" "$W/root/etc/fstab.before-petra-home-move"
(cd "$W/home" && find . -type f -exec sha256sum {} + | sort -k2) > "$W/sums.after"
check "every file came back, byte for byte"            diff "$W/sums.before" "$W/sums.after"
check "including the one added after the first copy"   grep -q "later.txt" "$W/sums.after"
check "hard links are still links"                     test "$(stat -c %i "$W/home/dennis/hardlink.txt")" = "$(stat -c %i "$W/home/dennis/Documents/f1.txt")"
check "symbolic links are still links"                 test "$(readlink "$W/home/dennis/symlink.txt")" = Documents/f2.txt
check "ACLs came back"                                 bash -c "getfacl -pn '$W/home/dennis/Documents/f3.txt' | grep -q '^user:4242:r--'"
check "extended attributes came back"                  bash -c "getfattr -n user.petra --only-values '$W/home/dennis/Documents/f4.txt' | grep -qx kept"
check "owners and modes came back"                     test "$(stat -c %u:%a "$W/home/hmtester/.config/token")" = "4242:600"
check "SELinux relabels at the next start"             test -e "$W/root/.autorelabel"
check "it notes that it finished"                      grep -q '^finished=' "$W/root/etc/petra-home-move.conf"
check "the copy is kept"                               test -s "$D/home-copy/dennis/big.bin"
check "nothing is left mounted by it"                  bash -c "! findmnt /mnt/petra-sysroot && ! findmnt /mnt/petra-oldhome"
umount "$W/root" "$W/home"
out=$(bash "$D/petra-home-move" finish 2>&1); rc=$?
[ "$rc" = 0 ] && grep -q "Starting at: fill" <<< "$out" && ok "running it again only re-checks" || { bad "second run"; echo "$out" | sed 's/^/      /'; }

# --- carrying on after a power cut, right after the old /home was removed ------------------
L lvremove -qy "$VG/home" >/dev/null
out=$(bash "$D/petra-home-move" finish 2>&1); rc=$?
[ "$rc" = 0 ] && grep -q "Starting at: grow" <<< "$out" && ok "a run cut off after removing /home carries on" || { bad "resume"; echo "$out" | sed 's/^/      /'; }
mount "/dev/$VG/home" "$W/home" 2>/dev/null
(cd "$W/home" && find . -type f -exec sha256sum {} + | sort -k2) > "$W/sums.again"
check "  and every file is back again"                 diff "$W/sums.before" "$W/sums.again"
umount "$W/home"

# --- a /home it did not make and did not plan for is refused -------------------------------
L lvremove -qy "$VG/home" >/dev/null && L lvcreate -qy -Wy -Zy -l 100%FREE -n home "$VG" >/dev/null && mkfs.xfs -q "/dev/$VG/home"
expect_stop "a /home neither planned nor made by it is refused" "neither the /home" bash "$D/petra-home-move" finish

echo
echo "petra-home-move on LVM: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
