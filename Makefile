.PHONY: build check ci clean

build:
	python scripts/build.py

check: build
	python scripts/check.py

ci: check

clean:
	rm -f dropship_filters-*.txt
