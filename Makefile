# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
# phosphor-release uses deps, test, tarballs and appimage. Everything is scripts/build-release.sh.
.PHONY: deps test tarballs dist appimage rpm flatpak packages

deps:
	@for p in rpmbuild:rpm-build readelf:binutils desktop-file-validate:desktop-file-utils appstream-util:libappstream-glib curl:curl; do \
	  command -v $${p%%:*} >/dev/null || missing="$$missing $${p##*:}"; done; \
	  [ -z "$$missing" ] || { echo "sudo dnf install -y$$missing"; sudo dnf install -y $$missing; }

.venv/ready: pyproject.toml
	python3 -m venv .venv
	.venv/bin/pip install -q -e ".[gui,dev]"
	touch $@

test: .venv/ready
	QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q

tarballs dist:
	bash scripts/build-release.sh tarballs

appimage rpm flatpak:
	bash scripts/build-release.sh $@

packages:
	bash scripts/build-release.sh
