# The number model inside cmix

[`number-line.patch`](number-line.patch) adds one model and two mixers to [cmix](https://github.com/byronknoll/cmix) version 21: the model reads the cells of delimited tables as
numbers and gives the mixers its prediction of the next bit, and the two mixers choose their weights by the place in the table. Nothing else is changed. The model itself is
the same three header files that our own mixer and the patch for paq8px use.

```sh
git clone https://github.com/byronknoll/cmix && cd cmix && git checkout v21
patch -p1 < /path/to/this/folder/number-line.patch
cp /path/to/this/repository/cm3/{numbers,origins,cells}.hpp src/models/
make CC=clang++ "LFLAGS=-std=c++17 -Wall -Ofast -march=native -include cstdint" cmix
```

With `CMIX_WITHOUT_NUMBERS` set in the environment the changed program leaves the model out and writes the archives of cmix 21. Archives made with the model can only be
read by the changed program.

The patch is a change to cmix and therefore under its licence, the GNU GPL (the licence file of cmix is version 3). The three header files are under the MIT licence of this repository.
