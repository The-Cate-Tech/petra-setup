# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
# The RPM is the only package (docs/DECISIONS.md, D-98). It is made by scripts/build-release.sh.
.PHONY: deps test rpm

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

rpm:
	bash scripts/build-release.sh
