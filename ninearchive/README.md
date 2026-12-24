# 9archive

S5's standard archive format: plain S5 source files that carry up to four
members, one per 90° rotation, with no metadata stored inside the archive.

## Format

An archive is a diagonal stack of one-shot and/or nested four-way layer grids
separated by blank rows and columns (`rot90.stack_grids`). Each layer expresses
a nonempty, error-free S5 program on every rotation, so rotating the whole
archive by 0°, 90°, 180°, or 270° runs a different member (or set of members)
without error. Four quarter-turns restore the original text.

Since the S5 tokenizer ignores anything that is not a token, the blank grid
structure and reversed vertical tokens are harmless filler when read by `s5`.

## CLI

```
9archive pack -o OUTPUT FILE [FILE ...]
9archive extract ARCHIVE FILE [FILE ...]
```

Both commands list the member filenames; `pack` prints `<- name` and `extract`
prints `-> name` for each member. Up to 4 files are accepted per command.

* An output extension `.9ar` is level 1. When any input is a `.9*ar` archive,
  one `9` is added: `.9ar` → `.99ar`, `.99ar` → `.999ar`, etc.
* Archive inputs are embedded verbatim as their own layer, preserving all of
  their nested members byte-for-byte on extract.
* Other inputs are canonicalized to their recognized S5 token stream; empty
  or syntactically invalid sources are rejected.

`python -m ninearchive` is equivalent to the `9archive` console script.

## Example

```sh
python -m ninearchive pack -o bundle.9ar a.s5 b.s5 c.s5 d.s5
python -m ninearchive extract bundle.9ar a.s5 b.s5 c.s5 d.s5
python -m s5 bundle.9ar
```
