PY ?= python3

.PHONY: all logo cad previews test package

all: cad previews test package

logo:
	$(PY) tools/make_logo_outline.py

cad:
	cd cad && $(PY) sparsh_cad.py

previews:
	cd cad && $(PY) render_cad.py

test:
	$(PY) tests/stress_tests.py

package: test
	$(PY) tools/build_package.py
