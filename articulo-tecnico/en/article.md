# Technical article: Base Edition for Python 3.14 in small projects

Base Edition 1.0.1 (2026-12-31). License: free of charge to use, not open source — see `../../LICENSE`.

> Authorship and disclosure: ghostbar's own project, assisted by Shadow, a
> Muse AI (Muse Spark). The Base Edition is free of charge to use (not open source); the complete
> edition is still in beta, is not included in this repository or publicly
> available, and has no announced date or price.

## The problem

An AI agent can deliver a small program with green tests and still fail on
the first odd input: a BOM, a `NaN` amount, an impossible date or two files
wanting the same name. The Base Edition exists for that stretch: small,
single-purpose, single-user local projects, with Python 3.14.

## What the base does, at a high level

The base orders the work as build, measure, run a basic review of input
cases, and deliver with declared limits. It keeps the first version with its
fingerprint so fixes can be checked against the already-good result. It is
not an installer or a service: it is a document package handed to the agent,
with no account or API key.

## Measured results

| Proof project | Verification | Measurement |
|---|---|---|
| CSV expense analyser | 15/15 tests, clean ruff | 100,000 rows in 1.2–3.8 s depending on run, 34.8 MiB traced |
| Safe file renamer | 16 tests, dry-run by default, no overwriting, undo journal | 10,000 files: dry-run 0.4 s, apply ~1.0 s, undo ~0.7 s |

Basic review found `NaN`/`Infinity` amounts, non-positive amounts, a BOM breaking the header, categories split by spaces and, in the renamer, a serious overwrite from duplicate destinations. Each fix kept a regression test.

## Advantages and trade-offs

Compared with asking for code with no method, the base leaves evidence:
tests, measurement, fingerprint and written limits. Compared with a complete
process, it is deliberately lighter and faster, in exchange for covering
less: basic review, not a deep audit or independent validation. That
trade-off is the point: loading the full process onto a local script would
be disproportionate, and for payments or multiuser work the base falls short
on purpose.

## Limits

- It does not cover payments, multiuser access, real time, sensitive data,
  public exposure or critical file, search, messaging or recovery systems.
  If any of that appears, it is time to move up an edition.
- Strict format, one implicit currency and implementation-dependent memory; undo covers one batch per journal. Measured up to 100,000 rows and 10,000 files; larger scale is not promised.
- Results come from these projects on this machine; no outcome is promised
  for another project.
- No individual support or fix deadlines are promised. Improvements come
  from feedback by people who test it, through GitHub Issues, with no
  personal data or credentials.

## Use

The base may be downloaded and used in your own projects, including
commercial ones, and copied or adapted for your own use, without selling or
redistributing the package itself or presenting it as your own work, and
without warranty. The complete edition, in beta, is outside these terms.

## Conclusion

The base does not promise the agent will always get it right; it promises
something checkable: the result is measured, obvious edges are reviewed even
when tests pass, and what was not verified is declared. In these proofs,
that was enough to find and fix real faults before delivery.
