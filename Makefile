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
	$(MAKE) unpack
	$(MAKE) pack

cover:
	$(PYTHON) py/cover.py

reset:
	$(PYTHON) py/reset.py

help:
	@echo "make setup   Install dependencies in .venv"
	@echo "make unpack  Convert the only HTML in 0-raw into 1-build (default)"
	@echo "make pack    Package its existing build into 2-dist"
	@echo "make dist    Unpack the only HTML in 0-raw, then package into 2-dist"
	@echo "make cover   Generate or replace 1-build/<source stem>/cover.jpg"
	@echo "make reset   Clear 0-raw and 1-build (keep .gitkeep); preserve 2-dist"
