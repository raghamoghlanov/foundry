# Coding standards

How code in this repository is written. Code review (Foundry stage 06) checks every change against this file: a breach of a rule written here fails the review.

On top of the rules below, the standard is: TypeScript `strict` with no type errors, a clean Biome run with the repo's config, and tests for every behaviour a ticket adds.

## Naming
- No single-character names, for variables, parameters, callbacks or type parameters. Write `tickets.filter((ticket) => ticket.isReady)`, not `ts.filter((t) => t.isReady)`.
- Names say what a thing is, in full words: `featureFolder`, not `fdir`.

## Control flow
- No `if` statements inside nested loops. Move the inner loop or the decision into a named function.
- Handle special cases first with an early return, so the main path is not indented.

## Modules and boundaries
- One topic per file: a file holds only closely related functions. No catch-all `utils`, `helpers` or `lib` file; a folder of that name holds one file per topic.

## Errors and logging

## Testing

## Dependencies
