PYTHON ?= python3

.PHONY: install test asm run

install:
	$(PYTHON) -m pip install -r requirements.txt

test:
	$(PYTHON) -m pytest -v

asm:
	$(PYTHON) -m src.assembler -i $(IN) -o $(OUT)

run:
	$(PYTHON) -m src.interpreter -i $(IN) -o $(OUT) -r $(RANGE)
