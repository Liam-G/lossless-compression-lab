CXX ?= g++
# not -ffast-math: p * (1 / q) is not p / q, and the origins of numbers (cm3/origins.hpp) need the last digit
CXXFLAGS ?= -O3 -std=c++20 -march=native -fno-math-errno -fno-trapping-math -fno-signed-zeros -fassociative-math

all: build/cm3

build/cm3: cm3/cm3.cpp $(wildcard cm3/*.hpp)
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@

TESTS = cells mixer numbers entropy formulas recurrences hints record columnar verify

# independent of each other: make -j4 test
test: $(TESTS:%=test-%)
$(TESTS:%=test-%): test-%: build/cm3
	python3 tests/test_$*.py

# tables, figures and numbers of the papers, from results/
RECORDS = $(wildcard results/*/*.json*)

paper/generated/numbers.tex: paper/analysis.py paper/robust.py $(RECORDS)
	python3 paper/analysis.py

paper/generated/line-numbers.tex: paper/analysis_numbers.py paper/analysis.py paper/robust.py $(RECORDS)
	python3 paper/analysis_numbers.py

paper: paper/generated/numbers.tex paper/generated/line-numbers.tex
	cd paper && latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex numbers.tex

check:
	python3 paper/analysis.py --check
	python3 paper/analysis_numbers.py --check

clean:
	rm -rf build
	cd paper && latexmk -c main.tex numbers.tex

.PHONY: all test paper check clean $(TESTS:%=test-%)
