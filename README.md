# Muse Python 3.14 Programming Methodology — Demo

[Español](README.es.md)

A working methodology for an AI agent programming in Python 3.14,
also cross-checked on Python 3.13. This repository is a
demonstration: it shows the problem and measurable
results with runnable sample projects. The beta is not included.

## The problem

AI-generated code usually works on the happy path and fails at the
boundaries. Later "improvements" can also silently change a result
that was already approved. Green tests prevent neither failure.

## Measurable results

| Included case | Type | Tests | Result |
|---|---|---|---|
| Task manager | CLI + JSON | 5/5 on 3.13 and 3.14 | 20 processes × 5 rounds with no data loss; same demo output on both versions |
| Static site generator | generation/incremental | 14/14 on 3.13 and 3.14 | 10,001 pages in 6.14 s; no changes, 0 rebuilt in 1.99 s |

In both cases the review found real failures in code whose tests
were already green, and the measured result was preserved.

Before/after example (static site): 434 lines / 7 tests in the
first version → 626 lines / 14 tests in the final version, with the same example
output on 3.13 and 3.14 (this repo pins 3.14).

## Sample projects

- [`samples/gestor-tareas-python`](samples/gestor-tareas-python) —
  task manager. Run: `uv run --python 3.14 python -m unittest
  test_gestor_tareas`.
- [`samples/prueba-sitio-estatico-python`](samples/prueba-sitio-estatico-python)
  — static site generator with incremental rebuilds and broken-link
  detection. Run its tests the same way (`test_sitio`).

Each sample includes a report in English (`REPORT.md`) and in
Spanish (`INFORME.md`) with its figures and limits.

## Also tested by another agent

The written process was applied by Claude, a different agent, to a
new CSV inspector program: 11/11 tests, 1,000,000 rows measured, 4
real failures found and fixed, limitations declared in its own
report. See the [central repository](https://github.com/ghosrtbar/muse-programming-methodology/tree/main/claude-tests).

## Limitations, honestly

- Review does not replace fuzzing, human review or testing in the
  real environment.
- Applying the full process to a trivial program can be overhead.
- Comparing results requires deterministic or comparable output.
- It guarantees neither performance nor absence of failures.

## Demo vs. beta

This demo shows the problem, results and two runnable
samples. The beta contains the methodology. It is organized by function — methodology explains, process executes, criteria evaluate — with separate, self-contained packages per language. It is not detailed here and will keep expanding.

## Other demos
- [Rust](https://github.com/ghosrtbar/muse-rust-programming-methodology)
- [Python 3.13](https://github.com/ghosrtbar/muse-python-313-programming-methodology)
- [Python 3.14](https://github.com/ghosrtbar/muse-python-314-programming-methodology)

The beta: coming soon.

## License

No license is granted for this demo: all rights reserved.
