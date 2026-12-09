.DEFAULT_GOAL := unpack

PYTHON ?= .venv/bin/python

.PHONY: setup unpack pack dist cover reset help

setup:
	python3 -m venv .venv
	$(PYTHON) -m pip install -r requirements.txt

unpack:
	$(PYTHON) py/unpack.py

pack:
	$(PYTHON) py/pack.py

dist:
	$(PYTHON) py/unpack.py
	$(PYTHON) py/pack.py

cover:
	$(PYTHON) py/cover.py

reset:
	$(PYTHON) py/reset.py

help:
	@echo "make setup   Install dependencies in .venv"
	@echo "make unpack  Unpack all HTML files in 0-raw into 1-build (default)"
	@echo "make pack    Package each source's existing build into 2-dist"
	@echo "make dist    Unpack all HTML files, then package the builds"
	@echo "make cover   Generate or replace covers for all HTML files"
	@echo "make reset   Clear 0-raw and 1-build (keep .gitkeep); preserve 2-dist"
