---
name: A step did not work
about: A command failed, or a step did something other than what it said
---

**Step** (its id from `petra-setup list`):

**Edition and version** (`petra-setup --version`):

**System** (paste `petra-setup check`):

**What happened**
The command that failed and what it printed. The log is in `~/.local/state/petra-setup/`.
Read it before pasting: it holds the output of every command in that run.

**For a storage step**, also paste `lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS` and
`cat /etc/fstab`. Leave out serial numbers if you prefer.

**What you expected**

Security problems: do not file them here. See SECURITY.md.
