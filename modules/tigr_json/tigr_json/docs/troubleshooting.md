# Troubleshooting

## Error codes of `tigr_json`

| Code | `parse_object` | `parse_array` |
|---|---|---|
| 0 | success | success |
| 1 | input larger than `max_bytes`, or `max_depth` below 1 | same |
| 2 | does not start with `{` | does not start with `[` |
| 3 | a key is not a string (also a trailing comma) | bad element (also a trailing comma, or nesting too deep) |
| 4 | bad key string | expected `,` or `]` |
| 5 | repeated key | input ended early |
| 6 | expected `:` | text after the closing `]` |
| 7 | bad value, or nesting too deep | |
| 8 | expected `,` or `}` | |
| 9 | input ended early | |
| 10 | text after the closing `}` | |

A truncated document can also report the code of the step that was cut off.

## A method returns the fallback

- Check `error_code`: after a failed parse every method returns the fallback and `size()` is `0`.
- `text` only reads strings and `integer` only reads plain integers. Use `raw` to see the token.

## `sj_parse` returns `ok == False`

The value tree reports no position. Common causes are a trailing comma, comments, text after the value, more than 127 levels of nesting, a number too large for f64, and, with `sj_parse_bytes`, invalid UTF-8 or a NUL byte.

## Known issue: unsigned readers can trap

`sj_dec_uint` and the readers built on it (`sj_dec_u8`, `u16`, `u32`, `u64`, `usize`) stop the program with `ValueError` when the field is a 19-digit integer from `9223372036854775808` to `9999999999999999999`. They do not set `d.ok` to `False`. For untrusted input, check first: when `len(v.num) == 19` and `v.num > "9223372036854775807"`, reject the value.

## `d.ok` is `False`

A required field is missing, a field has the wrong type or is `null`, a number does not fit, or `sj_dec_only` or `sj_dec_no_dups` rejected a key. See [Typed readers](typed-readers.md).
