This language is, like many esolangs, a very cruel joke. 
In addition to the Turing tar-pit semantics and bizarre computing abstraction,
and in fact, *far* more important than them are:
1. "set" is maximally polysemous
2. both human and LLM tokenizers have a tendency to collapse similar items under stress

Minor features:
* Nearly every tradeoff that a useful language would make, has been made:
   1. in the opposite direction,
   2. ignored, or
   3. been replaced with a lose/lose situation.
      1. We did allow for more than one simultaneous `O(1)` LUT to exist but it was hard-fought.
* Exponential reasoning difficulty
* Whitespace-agnostic
   * but go ahead and indent whatever you like
* No bitwise capability[\*](./README.md#values)
* No integer arithmetic[\*](./ARITHMETIC.md)
   * the language is, however, based loosely on the fundamental definition of number.
 * Concatenative, sometimes.
 * No archive metadata[\*](./ninearchive/README.md)
    * `9archive` is the standard `.9ar` format: up to four programs, one per 90° rotation,
      stored as ordinary S5 text so that `s5` runs the archive directly in every orientation.
    * Filenames are supplied on both pack and extract; nesting adds a `9` to the extension
      (`.9ar`, `.99ar`, ...) to carry more than four files without a header.
