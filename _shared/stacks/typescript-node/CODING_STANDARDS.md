# Coding standards

How code in this repository is written. Code review (Foundry stage 06) checks every change against this file: a breach of a rule written here fails the review.

On top of the rules below, the standard is: TypeScript `strict` with no type errors, a clean Biome run with the repo's config, and tests for every behaviour a ticket adds.

## Naming
- No single-character names, for variables, parameters, callbacks or type parameters. Write `tickets.filter((ticket) => ticket.isReady)`, not `ts.filter((t) => t.isReady)`.
- Names say what a thing is, in full words: `featureFolder`, not `fdir`.

## Control flow
`if` statements and loops are fine; deep nesting and long chains are not.
- Never nest loops three deep.
- Avoid nesting loops two deep. Prefer moving the inner loop into a named function; keep it only when that would be harder to read.
- Avoid stacking many `if` / `else if` statements, nested or in a row. Prefer early returns, a lookup table or a named function. One or two simple conditions are fine.

## Modules and boundaries
- One topic per file: a file holds only closely related functions. No catch-all `utils`, `helpers` or `lib` file; a folder of that name holds one file per topic.

## Errors and logging

## Testing

## Dependencies
