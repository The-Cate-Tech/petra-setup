# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
#
# RPM for Rocky Linux 10 and RHEL 10: the package GNOME Software shows. Build it with
#   scripts/build-release.sh rpm
# It builds with no network: the two Qt wheels are in the vendored tarball. Qt is carried
# along because Enterprise Linux has PySide6 only in EPEL, and this program is what sets
# EPEL up (docs/DECISIONS.md, D-93). Python is the system's own.

# Prebuilt official libraries inside: nothing to strip, split into debuginfo or rewrite.
%global debug_package %{nil}
%global _build_id_links none
%global __os_install_post %{nil}
# They are private: never offered to other packages. What is needed is listed by hand.
%global __provides_exclude_from ^%{_libdir}/%{name}/.*$
%global __requires_exclude_from ^%{_libdir}/%{name}/.*$
%global appid io.github.the_cate_tech.PetraSetup

Name:           phosphor-petra-installer
Version:        0.5.0
Release:        1%{?dist}
Summary:        Set up a new Rocky Linux or RHEL 10 desktop, each step shown first
# The program is GPL-3.0-or-later. The rest are the bundled Qt parts; every text is in the package.
License:        GPL-3.0-or-later AND LGPL-3.0-only AND BSD-3-Clause AND BSD-2-Clause AND MIT AND Unicode-3.0 AND Zlib AND FTL AND IJG AND Apache-2.0
URL:            https://github.com/The-Cate-Tech/petra-setup
Source0:        %{url}/releases/download/v%{version}/%{name}-%{version}-vendored.tar

ExclusiveArch:  x86_64

BuildRequires:  binutils
BuildRequires:  python3 >= 3.12
BuildRequires:  desktop-file-utils
BuildRequires:  libappstream-glib
# what the steps themselves are made of
Requires:       python3 >= 3.12
Requires:       dnf
Requires:       dnf-plugins-core
Requires:       gnupg2
Requires:       curl
Requires:       sudo
Requires:       util-linux
Requires:       xdg-utils
Requires:       hicolor-icon-theme
# what Qt links to, by soname. GTK 3 is used only by the plug-in that follows GNOME's theme
# settings, and is loaded only if it is there.
Requires:       libEGL.so.1()(64bit)
Requires:       libGL.so.1()(64bit)
Requires:       libX11-xcb.so.1()(64bit)
Requires:       libX11.so.6()(64bit)
Requires:       libdbus-1.so.3()(64bit)
Requires:       libfontconfig.so.1()(64bit)
Requires:       libfreetype.so.6()(64bit)
Requires:       libgcc_s.so.1()(64bit)
Requires:       libglib-2.0.so.0()(64bit)
Requires:       libgthread-2.0.so.0()(64bit)
Requires:       libstdc++.so.6()(64bit)
Requires:       libwayland-client.so.0()(64bit)
Requires:       libwayland-cursor.so.0()(64bit)
Requires:       libwayland-egl.so.1()(64bit)
Requires:       libxcb-cursor.so.0()(64bit)
Requires:       libxcb-glx.so.0()(64bit)
Requires:       libxcb-icccm.so.4()(64bit)
Requires:       libxcb-image.so.0()(64bit)
Requires:       libxcb-keysyms.so.1()(64bit)
Requires:       libxcb-randr.so.0()(64bit)
Requires:       libxcb-render-util.so.0()(64bit)
Requires:       libxcb-render.so.0()(64bit)
Requires:       libxcb-shape.so.0()(64bit)
Requires:       libxcb-shm.so.0()(64bit)
Requires:       libxcb-sync.so.1()(64bit)
Requires:       libxcb-util.so.1()(64bit)
Requires:       libxcb-xfixes.so.0()(64bit)
Requires:       libxcb-xkb.so.1()(64bit)
Requires:       libxcb.so.1()(64bit)
Requires:       libxkbcommon-x11.so.0()(64bit)
Requires:       libxkbcommon.so.0()(64bit)
Requires:       libz.so.1()(64bit)
Requires:       libzstd.so.1()(64bit)

Provides:       petra-setup = %{version}-%{release}
Provides:       bundled(qt6-qtbase) = 6.12.1
Provides:       bundled(python3dist(pyside6-essentials)) = 6.12.1

%description
A fresh Rocky Linux 10 desktop does not play most video, cannot install Steam, and leaves
your second drive unmounted. This runs the steps that fix that. You tick what you want;
every step says why it exists and shows its exact commands before anything runs. The same
steps work in a terminal: petra-setup --cli.

It has no telemetry. It is made for Rocky Linux 10 and RHEL 10 with GNOME, and changes
nothing on anything else.

%prep
%autosetup

%build

%install
scripts/install-tree.sh vendor %{buildroot}%{_libdir}/%{name} notices
install -d %{buildroot}%{_bindir}
sed 's|@LIBDIR@|%{_libdir}/%{name}|' packaging/launcher.in > %{buildroot}%{_bindir}/petra-setup
chmod 755 %{buildroot}%{_bindir}/petra-setup
ln -s petra-setup %{buildroot}%{_bindir}/%{name}
install -Dm644 data/petra-setup.desktop %{buildroot}%{_datadir}/applications/petra-setup.desktop
install -Dm644 data/%{appid}.metainfo.xml %{buildroot}%{_metainfodir}/%{appid}.metainfo.xml
install -Dm644 data/petra-setup.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/petra-setup.svg
for n in 16 24 32 48 64 128 256 512; do
    install -Dm644 petra_setup/assets/icons/petra-setup-$n.png \
        %{buildroot}%{_datadir}/icons/hicolor/${n}x${n}/apps/petra-setup.png
done

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/petra-setup.desktop
appstream-util validate-relax --nonet %{buildroot}%{_metainfodir}/%{appid}.metainfo.xml
python3 -I -c 'import sys; sys.path.insert(0, "%{buildroot}%{_libdir}/%{name}"); sys.dont_write_bytecode = True; from petra_setup import catalog; print(len(catalog.STEPS), "steps")'

%files
%license notices/LICENSE notices/THIRD-PARTY.md notices/TRADEMARKS.md notices/SOURCES.txt notices/licenses
%doc notices/README.md notices/CHANGELOG.md docs/*.md
%{_bindir}/petra-setup
%{_bindir}/%{name}
%{_libdir}/%{name}/
%{_datadir}/applications/petra-setup.desktop
%{_metainfodir}/%{appid}.metainfo.xml
%{_datadir}/icons/hicolor/*/apps/petra-setup.*

%changelog
* Wed Dec 30 2026 Dennis Godowsky - 0.5.0-1
- Every Phosphor app, offered on the page it belongs with
- VLC and GNOME Disks make way for Phosphor Watch and Phosphor Disk
- Search, and a New to Linux starting point

* Thu Dec 24 2026 Dennis Godowsky - 0.4.1-1
- New icon: a black cog with PETRA in green
- The RPM is the only package

* Wed Dec 23 2026 Dennis Godowsky - 0.4.0-1
- First RPM: in GNOME Software through the Phosphor repository
