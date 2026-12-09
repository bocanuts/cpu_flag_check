.PHONY: help list check test

help:
	@echo "Available:"
	@echo "  make list  — list built-in CPU models"
	@echo "  make check — compute common flags (all built-in models)"
	@echo "  make test  — run the test suite"

list:
	python3 -m cpu_flag_check list

check:
	python3 -m cpu_flag_check check --json out/report.json --kvm out/kvm-profile.json

test:
	python3 -m unittest discover -v
