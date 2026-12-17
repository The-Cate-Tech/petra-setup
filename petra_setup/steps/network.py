# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Network: Tailscale, and a fixed address on the home network."""

from ..stepkit import OK, Cmd, Param, Step, key_check, on, repo_file
from ..system import SysInfo

TAILSCALE_REPO = """
[tailscale-stable]
name=Tailscale stable
baseurl=https://pkgs.tailscale.com/stable/rhel/10/$basearch
enabled=1
type=rpm
repo_gpgcheck=1
gpgcheck=1
gpgkey=https://pkgs.tailscale.com/stable/rhel/10/repo.gpg
"""
# The same key signs Tailscale's Fedora repository (checked 2026-12-06)
TAILSCALE_REPO_FEDORA = TAILSCALE_REPO.replace("/rhel/10/", "/fedora/")



def _has_network(info: SysInfo) -> tuple[str, str]:
    if not info.connection:
        return ("na", "No active NetworkManager connection with a default route was found.")
    return OK


def _static_values(values: dict, info: SysInfo) -> dict:
    return {"ip_only": values["address"].split("/")[0]}


_TAILSCALE_COMMANDS = (
    key_check("tailscale"),
    repo_file("tailscale", TAILSCALE_REPO, "Tailscale"),
    Cmd("sudo dnf install -y tailscale", "Install it."),
    Cmd("sudo systemctl enable --now tailscaled",
        "Start the service now and at every boot."),
    Cmd("sudo tailscale up --operator=\"$USER\"",
        "Sign this computer in. It prints a link: open it in a browser and approve "
        "the device. --operator lets you run `tailscale` without sudo afterwards.",
        interactive=True),
)

_TAILSCALE_FEDORA = {
    key_check("tailscale").run:
        key_check("tailscale", "https://pkgs.tailscale.com/stable/fedora/repo.gpg"),
    repo_file("tailscale", TAILSCALE_REPO, "Tailscale").run:
        repo_file("tailscale", TAILSCALE_REPO_FEDORA, "Tailscale"),
}


STEPS = (
    Step(
        id="tailscale", group="network", title="Tailscale",
        summary="Reach this computer from your other devices without opening a port.",
        why="Tailscale builds a private WireGuard network between your own devices. A "
            "media server or SSH becomes reachable from your phone anywhere, while "
            "nothing is exposed to the internet.",
        license="BSD-3-Clause (the client). Tailscale's coordination service is hosted "
                "and not open source",
        source_url="https://tailscale.com/kb/1511/install-rhel-10",
        check="rpm -q tailscale >/dev/null 2>&1 && systemctl is-enabled --quiet tailscaled",
        commands=_TAILSCALE_COMMANDS,
        notes=(
            "In the Tailscale admin console, turn on key expiry and device approval, so a "
            "lost or stolen computer cannot stay on your tailnet.",
            "A VPN kill switch (Proton VPN's, for one) can block tailnet traffic.",
            "With 'Tray icons' on, `tailscale systray` puts a Tailscale menu in the top "
            "bar. Add it to Tweaks' startup apps to have it every time.",
        ),
        undo=("sudo tailscale logout", "sudo dnf remove tailscale",
              "sudo rm /etc/yum.repos.d/tailscale.repo"),
        overrides=(on("fedora", source_url="https://tailscale.com/kb/1050/install-fedora",
                      commands=tuple(_TAILSCALE_FEDORA.get(c.run, c)
                                     for c in _TAILSCALE_COMMANDS)),),
    ),
    Step(
        id="static-ip", group="network", title="Fixed address on your home network",
        summary="Give this computer an address that never changes, set on the computer itself.",
        why="A server whose address moves breaks every app that remembers it. A router "
            "reservation does the same job, but an ISP's router is often managed from "
            "the ISP's cloud app, which then learns this computer's name and hardware "
            "address. Setting it here tells the router nothing.",
        license="NetworkManager (GPL-2.0-or-later), already installed",
        params=(
            Param("connection", "Connection", "The NetworkManager connection to change.",
                  default_from="connection"),
            Param("address", "Address", "With its prefix. Pick one high in the range, "
                  "outside what the router hands out.", kind="ipv4_prefix",
                  example="192.168.1.240/24"),
            Param("gateway", "Router", kind="ipv4", default_from="gateway"),
            Param("dns", "DNS server", "The router's address keeps lookups as they are now.",
                  kind="ipv4", default_from="gateway"),
        ),
        check="ip -4 -o addr show | awk '{print $4}' | grep -cxF @{address} >/dev/null",
        commands=(
            Cmd("if ip -4 -o addr show | awk '{print $4}' | cut -d/ -f1 | grep -cxF @{ip_only} >/dev/null; then\n"
                "  echo \"That is this computer's own address now: keeping it.\"\n"
                "elif ping -c 2 -W 1 @{ip_only} >/dev/null 2>&1; then\n"
                "  echo \"Something already answers on that address. Pick another.\"; exit 1\n"
                "fi",
                "Make sure no other device has the address (this computer's own current "
                "one is fine)."),
            Cmd("sudo nmcli connection modify @{connection} ipv4.method manual "
                "ipv4.addresses @{address} ipv4.gateway @{gateway} ipv4.dns @{dns}",
                "Store the fixed address in the connection."),
            Cmd("sudo nmcli connection up @{connection}",
                "Apply it. The link drops for a second."),
            Cmd("ip -4 -brief addr show && ping -c 2 @{gateway}",
                "Show the new address and check the router still answers."),
        ),
        derive=_static_values, when=_has_network,
        notes=(
            "The router does not know about this address, so it could hand the same one "
            "to another device. Choosing one near the top of the range makes that unlikely.",
            "Do not run this over SSH on the connection you are changing.",
            "Every app that stored the old address needs the new one.",
        ),
        undo=('sudo nmcli connection modify "<connection>" ipv4.method auto '
              'ipv4.addresses "" ipv4.gateway "" ipv4.dns ""',
              'sudo nmcli connection up "<connection>"'),
    ),
)
