CXX ?= c++
CXXFLAGS ?= -std=c++20 -O3 -DNDEBUG -Wall -Wextra -Wpedantic
SOURCES = dlx.cpp bitmask.cpp
HEADERS = grid.hpp sudoku.hpp
BENCH = ../../benchmarks
LIB = ../../backend_fastAPI/solver_algo/libsudoku.so
LOCAL = $(BENCH)/cases/repo.txt $(BENCH)/cases/unique.txt $(BENCH)/cases/search.txt
EXTRA = $(addprefix $(BENCH)/cases/,top95.txt hardest.txt top1465.txt forum1106.txt forum11plus.txt)

.PHONY: all shared test bench full fetch sanitizers
all: sudoku benchmark shared

shared: $(LIB)

$(LIB): library.cpp $(SOURCES) sudoku.hpp
	$(CXX) $(CXXFLAGS) -fPIC -shared library.cpp $(SOURCES) -o $@

sudoku: solve.cpp $(SOURCES) $(HEADERS)
	$(CXX) $(CXXFLAGS) solve.cpp $(SOURCES) -o $@

benchmark: benchmark.cpp $(SOURCES) $(HEADERS)
	$(CXX) $(CXXFLAGS) benchmark.cpp $(SOURCES) -o $@

tests: tests.cpp $(SOURCES) $(HEADERS)
	$(CXX) $(CXXFLAGS) tests.cpp $(SOURCES) -o $@

test: tests
	./tests

sanitizers: tests.cpp $(SOURCES) $(HEADERS)
	$(CXX) -std=c++20 -g -O1 -fsanitize=undefined,bounds -fno-sanitize-recover=all -fno-omit-frame-pointer tests.cpp $(SOURCES) -o tests_sanitized
	./tests_sanitized

bench: benchmark
	./benchmark local-run $(LOCAL)
	python3 $(BENCH)/summarize.py local-run

fetch:
	python3 $(BENCH)/fetch_cases.py --dest $(BENCH)/cases

full: benchmark fetch
	./benchmark full-run $(LOCAL) $(EXTRA)
	python3 $(BENCH)/summarize.py full-run
