# The number model inside paq8px

[`number-line.patch`](number-line.patch) adds one model to [paq8px](https://github.com/hxim/paq8px) v217 (commit `c84f576`): it reads the cells of delimited tables as
numbers and gives the mixer its prediction of the next bit. Nothing else is changed. The model itself is the same three header files that our own mixer uses.

```sh
git clone https://github.com/hxim/paq8px && cd paq8px && git checkout c84f576
git apply  /path/to/this/folder/number-line.patch
cp /path/to/this/repository/cm3/{numbers,origins,cells}.hpp src/model/
cd build && bash build-linux-with-gcc.sh
```

Archives of the changed program can only be read by the changed program.

The patch is a change to paq8px and therefore under its licence, the GNU GPL, version 2 or later. The three header files are under the MIT licence of this repository.
