# Unshut plain library format (`unshut-plain-1`)

A library is one file. Everything needed to search it is inside: vectors, text and a JSON footer.

```
[ vectors ][ text blocks ][ footer JSON ][ footer length: uint64 little-endian ]
```

## Vectors
`n x d` float16, row-major, starting at byte 0. Row `i` is the unit-length embedding of passage `i`
(`title + "\n" + text`), made with the model named in `manifest.model` (default `Snowflake/snowflake-arctic-embed-xs`,
CLS pooling, normalised). Questions are embedded with the model's query prefix
(`Represent this sentence for searching relevant passages: `). Score = dot product.

## Text
Records are UTF-8:

```
title | section | source | licence | date
passage text
```

Records are packed into blocks of about 64 KiB; each block is compressed on its own with zstandard. Block `b` starts
at `text_off + block_offs[b]` and ends at `text_off + block_offs[b + 1]`. Passage `i` is at
`pos[i] = [block, offset inside the decompressed block, length in bytes]`.

## Footer
```json
{
  "format": "unshut-plain-1",
  "n": 122, "d": 384,
  "text_off": 187392,
  "block_offs": [0, 51234, ...],
  "pos": [[0, 0, 812], ...],
  "manifest": {"name": "...", "built": "2026-12-08", "model": "Snowflake/snowflake-arctic-embed-xs", "passages": 122}
}
```

The last 8 bytes of the file give the footer's length. Readers seek to the end, read the footer, then read vectors
and text blocks directly from disk (or with HTTP range requests), so a library never has to fit in memory.

## Compressed libraries
Large libraries (all of Wikipedia) use a compressed layout with its own footer (`meta` + `sections`). `unshut/reader.py`
reads it. It stores about 128 bytes of vector codes per passage instead of `2 x d`.
