---
type: policy
---
# Coding standards

How code in this repository is written. Code review (Foundry stage 06) checks every change against this file: a breach of a rule written here fails the review.

On top of the rules below, the standard is: TypeScript `strict` with no type errors, a clean Biome run with the repo's config, and tests for every behaviour a ticket adds.

## Naming
- No single-character names, for variables, parameters, callbacks or type parameters. Write `tickets.filter((ticket) => ticket.isReady)`, not `ts.filter((t) => t.isReady)`.
- Names say what a thing is, in full words: `featureFolder`, not `fdir`.

## Fixed values
No magic strings: code never compares against, switches on, returns or passes a bare string literal that carries meaning.
- A value that is one of a fixed set (an order status, a role, a mode) is an object enum: a `const` object with `as const`, plus a type of the same name for its values. It lives in the file that owns its topic. A comment above each member says what it means.
  ```ts
  export const OrderStatus = {
    /** Placed, not yet paid. */
    PENDING: "pending",
    /** Paid and waiting to ship. */
    PAID: "paid",
    /** Handed to the carrier. */
    SHIPPED: "shipped",
  } as const;
  export type OrderStatus = (typeof OrderStatus)[keyof typeof OrderStatus];
  ```
- Never use TypeScript's built-in `enum`. It compiles to slower runtime code and doesn't work with Node's type stripping.
- Any other meaningful string is a named constant: write `branch === MAIN_BRANCH`, not `branch === "main"`. Define it once, in the file that owns its topic, and import it everywhere else.
- Text written only for people to read, such as log lines and error messages, doesn't count as a magic string.
- Tests use the raw strings, so a test fails if an enum's value changes by accident.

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
