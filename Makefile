CXX ?= g++
CXXFLAGS ?= -O3 -std=c++20 -march=native -ffast-math

all: build/cm3

build/cm3: cm3/cm3.cpp $(wildcard cm3/*.hpp)
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@

test: build/cm3
	python3 tests/test_mixer.py
	python3 tests/test_formulas.py
	python3 tests/test_recurrences.py
	python3 tests/test_hints.py

# tables, figures and numbers of the paper, from results/
paper/generated/numbers.tex: paper/analysis.py $(wildcard results/*/*.json*)
	python3 paper/analysis.py

paper: paper/generated/numbers.tex
	cd paper && latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex

check: paper/generated/numbers.tex
	python3 paper/analysis.py --check

clean:
	rm -rf build
	cd paper && latexmk -c main.tex

.PHONY: all test paper check clean
