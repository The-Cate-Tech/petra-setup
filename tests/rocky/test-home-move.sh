#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Test for helpers/petra-home-move inside a privileged Rocky Linux 10 container
# (docs/TESTING.md). The container has no device-mapper, so no volume can be activated
# or mounted: what is tested here is every refusal the helper makes before it would
# touch a volume, and that a hostile or broken plan is never acted on. The move itself
# is for a virtual machine first (docs/STORAGE.md, "Trying it on a virtual machine").
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
HM="$HERE/../../petra_setup/helpers/petra-home-move"
pass=0; fail=0
ok()  { echo "PASS  $*"; pass=$((pass + 1)); }
bad() { echo "FAIL  $*"; fail=$((fail + 1)); }
expect_stop() { local w=$1 want=$2; shift 2; if out=$("$@" 2>&1); then bad "$w (it ran)"; elif grep -q "$want" <<< "$out" && ! grep -q "unexpectedly" <<< "$out"; then ok "$w"; else bad "$w (wrong reason)"; echo "$out" | sed 's/^/      /'; fi; }

dnf -q -y install rsync xfsprogs lvm2 util-linux >/dev/null 2>&1
W=$(mktemp -d /var/tmp/hm.XXXXXX)
LOOPS=()
made_live=0
cleanup() {
    vgremove -y --devicesfile "" petratest >/dev/null 2>&1
    umount "$W/copydrive" 2>/dev/null
    for l in "${LOOPS[@]}"; do losetup -d "$l" 2>/dev/null; done
    [ "$made_live" = 0 ] || rmdir /run/initramfs/live /run/initramfs 2>/dev/null
    rm -rf "$W"
}
trap cleanup EXIT
loop() { truncate -s "$2" "$W/$1.img"; local l; l=$(losetup -f --show "$W/$1.img"); LOOPS+=("$l"); echo "$l"; }

COPYDEV=$(loop copy 512M); mkfs.xfs -q "$COPYDEV"
mkdir -p "$W/copydrive" "$W/notmounted" && mount "$COPYDEV" "$W/copydrive"

# --- on the installed system ------------------------------------------------------------
expect_stop "a size must be whole GiB"                "whole GiB"            bash "$HM" plan "$W/copydrive" 150GB
expect_stop "a size of nothing is refused"            "whole GiB"            bash "$HM" plan "$W/copydrive" 0G
expect_stop "a size that is a command is refused"     "whole GiB"            bash "$HM" plan "$W/copydrive" '150G;reboot'
expect_stop "the copy must go to a mounted drive"     "not a mounted drive"  bash "$HM" plan "$W/notmounted" 150G
expect_stop "/home must be a volume of its own"       "not a volume of its own" bash "$HM" prepare "$W/copydrive" 150G
[ ! -e "$W/copydrive/petra-home-move" ] && ok "a refused prepare copies nothing" || bad "prepare wrote something"

# --- on the live USB ----------------------------------------------------------------------
D="$W/copydrive/petra-home-move"
mkdir -p "$D"
cp "$HM" "$D/petra-home-move"
run() { bash "$D/petra-home-move" finish "$@"; }
expect_stop "finish needs a plan"                     "no plan"              run
good_plan() {
    printf '# test\nvg=petratest\nroot_lv=root\nhome_lv=home\nroot_fs=xfs\nhome_fs=xfs\nroot_uuid=11111111-1111-1111-1111-111111111111\nhome_uuid=22222222-2222-2222-2222-222222222222\nnew_root_gib=150\nmachine_id=0123456789abcdef0123456789abcdef\n' > "$D/plan"
}
good_plan; sed -i 's/^vg=.*/vg=rl$(reboot)/' "$D/plan"
expect_stop "a plan value with shell in it is refused" "unexpected value"    run
good_plan; sed -i 's/^vg=.*/vg=rl; rm -rf \//' "$D/plan"
expect_stop "a plan value with spaces is refused"     "unexpected value"     run
good_plan; echo "PATH=/tmp" >> "$D/plan"
expect_stop "a plan line it does not know is refused" "unknown line"         run
good_plan; sed -i '/^home_uuid=/d' "$D/plan"
expect_stop "an incomplete plan is refused"           "incomplete"           run
good_plan; sed -i 's/^home_fs=.*/home_fs=btrfs/' "$D/plan"
expect_stop "a filesystem it does not handle is refused" "does not handle"   run
good_plan; sed -i 's/^new_root_gib=.*/new_root_gib=150G/' "$D/plan"
expect_stop "a size in the plan must be a number"     "not a number"         run
good_plan
if [ -d /run/initramfs/live ]; then bad "this container looks like a live USB already"; else
    expect_stop "finish refuses the installed system" "live USB"             run
    mkdir -p /run/initramfs/live && made_live=1
fi
expect_stop "prepare refuses the live USB"            "this is the live USB" bash "$HM" plan "$W/copydrive" 150G
expect_stop "finish needs the copy"                   "copy .* is missing"   run
mkdir -p "$D/home-copy"
expect_stop "a volume group that is not there stops it, naming encryption" "unlock it first" run
PV=$(loop pv 256M)
vgcreate -q --devicesfile "" petratest "$PV" >/dev/null 2>&1
if vgs --devicesfile "" petratest >/dev/null 2>&1; then
    # LVM reads the devices file; with none, it sees every disk, as on the live USB
    expect_stop "a group that cannot be activated stops it" "could not activate\|is not the system volume" run
else
    echo "SKIP  (could not make a test volume group here)"
fi
grep -q "petratest" <<< "$(lvs --devicesfile "" --noheadings -o vg_name 2>/dev/null)" \
    && bad "a volume was made" || ok "no volume was made or removed"

echo
echo "petra-home-move: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
