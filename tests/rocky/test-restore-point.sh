#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Integration test for helpers/petra-restore-point inside a privileged Rocky Linux 10
# container (docs/TESTING.md). The "system" is the container's own /, the restore-point
# drive is an XFS loop device, and the full restore goes into a scratch copy.
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
RP="$HERE/../../petra_setup/helpers/petra-restore-point"
pass=0; fail=0
ok()  { echo "PASS  $*"; pass=$((pass + 1)); }
bad() { echo "FAIL  $*"; fail=$((fail + 1)); }
expect_ok()   { local w=$1; shift; if out=$("$@" 2>&1); then ok "$w"; else bad "$w"; echo "$out" | sed 's/^/      /'; fi; }
expect_stop() { local w=$1 want=$2; shift 2; if out=$("$@" 2>&1); then bad "$w (it ran)"; elif grep -q "$want" <<< "$out"; then ok "$w"; else bad "$w (wrong reason)"; echo "$out" | sed 's/^/      /'; fi; }

dnf -q -y install rsync xfsprogs >/dev/null 2>&1
[ -e /etc/machine-id ] && [ -s /etc/machine-id ] || systemd-machine-id-setup >/dev/null 2>&1 || echo 0123456789abcdef0123456789abcdef > /etc/machine-id
work=$(mktemp -d)
truncate -s 24G "$work/rp.img"
export MIN_FREE_GB=1
L=$(losetup -f --show "$work/rp.img")
mkfs.xfs -q "$L"
mkdir -p /mnt/rptest && mount "$L" /mnt/rptest
cleanup() { umount /mnt/rptest 2>/dev/null; losetup -d "$L"; rm -rf "$work" /mnt/rptest /etc/petra-restore-point.conf /home/rptester; userdel rptester 2>/dev/null; }
trap cleanup EXIT
mkdir -p /mnt/notmounted

expect_stop "a folder that is not a drive is refused"   "not mounted" bash "$RP" configure /mnt/notmounted 7 system
expect_stop "keep must be 1 to 60"                      "keep 1 to 60" bash "$RP" configure /mnt/rptest 0 system
expect_ok   "configure"                                 bash "$RP" configure /mnt/rptest 3 system
grep -q "^DEST=/mnt/rptest$" /etc/petra-restore-point.conf && ok "settings written" || bad "settings"
[ "$(stat -c %a /mnt/rptest/petra-restore-points)" = 700 ] && ok "root-only folder" || bad "folder mode"
[ -x /mnt/rptest/petra-restore-points/petra-restore-point ] && ok "a copy for the live USB" || bad "no copy"
echo "version 1" > /etc/petra-test-file
useradd -m rptester 2>/dev/null; echo "mine" > /home/rptester/note.txt
echo "# stale" > /mnt/rptest/petra-restore-points/petra-restore-point
expect_ok   "first restore point"                       bash "$RP" create "First"
cmp -s "$RP" /mnt/rptest/petra-restore-points/petra-restore-point && ok "it refreshes the live-USB copy" || bad "stale live-USB copy"
sleep 1.1
echo "version 2" > /etc/petra-test-file
expect_ok   "second restore point"                      bash "$RP" create --auto Daily
repo=$(echo /mnt/rptest/petra-restore-points/*/)
mapfile -t names < <(ls "$repo")
[ "${#names[@]}" = 2 ] && ok "two restore points" || bad "found ${#names[@]}"
a="$repo/${names[0]}/root/usr/bin/bash"; b="$repo/${names[1]}/root/usr/bin/bash"
[ "$(stat -c %i "$a")" = "$(stat -c %i "$b")" ] && ok "an unchanged file is shared (hard link)" || bad "bash copied twice"
[ "$(cat "$repo/${names[0]}/root/etc/petra-test-file")" = "version 1" ] && ok "the first keeps version 1" || bad "v1"
[ "$(cat "$repo/${names[1]}/root/etc/petra-test-file")" = "version 2" ] && ok "the second has version 2" || bad "v2"
[ -e "$repo/${names[0]}/root/home/rptester/note.txt" ] && bad "home included in system mode" || ok "home left out in system mode"
[ -e "$repo/${names[0]}/root/proc/1" ] && bad "/proc copied" || ok "/proc left out"
[ -e "$repo/${names[0]}/root/mnt/rptest" ] && [ -z "$(ls -A "$repo/${names[0]}/root/mnt/" 2>/dev/null)" ] || ok "the restore drive is not copied into itself"
stat -c %U "$repo/${names[0]}/root/etc/shadow" | grep -x root >/dev/null && ok "owners kept" || bad "owner"
bash "$RP" list | grep "First" >/dev/null && ok "list shows the comment" || bad "list"
bash "$RP" list --json | python3 -c 'import json,sys; d=json.load(sys.stdin); assert len(d["restore_points"]) == 2' && ok "list --json parses" || bad "json"
for _ in 3 4 5; do sleep 1.1; bash "$RP" create --auto Daily >/dev/null 2>&1; done
autos=$(grep -l '^kind=auto' "$repo"/*/info | wc -l)
[ "$autos" = 3 ] && ok "only the newest 3 automatic ones are kept" || bad "kept $autos automatic"
grep -q '^comment=First' "$repo"/*/info && ok "a hand-made one is never pruned" || bad "manual pruned"
grep -q "^arch=$(uname -m)$" "$repo"/*/info && grep -q '^root_uuid=' "$repo"/*/info \
    && ok "it records the architecture and the system's filesystem" || bad "arch and root_uuid not recorded"
first=$(grep -l '^comment=First' "$repo"/*/info | xargs dirname | xargs basename)
SUDO_USER=rptester SUDO_UID=$(id -u rptester) SUDO_GID=$(id -g rptester) \
    expect_ok "restore a file"                          bash "$RP" restore-file "$first" /etc/petra-test-file
[ "$(cat /home/rptester/Restored/"$first"/etc/petra-test-file)" = "version 1" ] && ok "the old version came back" || bad "content"
[ "$(stat -c %U /home/rptester/Restored/"$first"/etc/petra-test-file)" = rptester ] && ok "and belongs to the person" || bad "owner"
[ "$(cat /etc/petra-test-file)" = "version 2" ] && ok "the live file was not touched" || bad "live file changed"
expect_stop "a path with .. is refused"                 "may not contain" bash "$RP" restore-file "$first" /etc/../etc/shadow
expect_stop "a made-up name is refused"                 "not the name" bash "$RP" restore-file 'x;y' /etc/hosts
# whole-system restore into a scratch "system"
# a sparse XFS image, not tmpfs: the container's / can be bigger than half the memory
truncate -s 24G "$work/sys.img" && mkfs.xfs -q "$work/sys.img"
mkdir -p "$work/sys" && mount -o loop "$work/sys.img" "$work/sys"
rsync -aAXH --exclude=/proc/ --exclude=/sys/ --exclude=/dev/ --exclude=/run/ --exclude=/mnt/ --exclude=/tmp/ / "$work/sys/" 2>/dev/null
echo "broken" > "$work/sys/etc/petra-test-file"; echo junk > "$work/sys/etc/added-later"
expect_stop "restore refuses /"                         "not /" bash "$RP" restore --from "$repo/$first" --to /
expect_ok   "restore a whole system"                    bash "$RP" restore --from "$repo/$first" --to "$work/sys"
[ "$(cat "$work/sys/etc/petra-test-file")" = "version 1" ] && ok "the system is back to version 1" || bad "restore content"
[ -e "$work/sys/etc/added-later" ] && bad "a later file survived" || ok "files added later are removed"
[ -e "$work/sys/.autorelabel" ] && ok "SELinux relabel at next start" || bad "no .autorelabel"
umount "$work/sys"
expect_ok   "delete one"                                bash "$RP" delete "$first"
umount /mnt/rptest
expect_stop "an unplugged drive is never written to"    "not mounted" bash "$RP" create "Unplugged"
[ -z "$(ls -A /mnt/rptest)" ] && ok "nothing was written to the empty folder" || bad "wrote to the folder"
echo; echo "petra-restore-point: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
