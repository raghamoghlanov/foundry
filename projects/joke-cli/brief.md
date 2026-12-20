# Brief: Joke CLI

Written in stage 00 from the grilling session. Stage 01 reads it.

## Problem
Foundry has never run end to end with real agents. It needs a product small enough to finish quickly, but real enough to exercise every stage. The product itself solves a light one: print a joke in the terminal on demand, without a browser or internet.

## Users
The owner, running the tool from the repo folder on their own Mac.

## MVP scope
About 3 small tickets. The second and third behaviours build on the first.

1. `joke` prints one random joke from a built-in list.
2. `joke --category <name>` picks only from that category. An unknown category prints an error that lists the valid names, and exits with an error code.
3. `joke --list-categories` prints each category and how many jokes it has.

`joke --help` explains the options.

The built-in list has about 30 short, clean jokes in English, spread over the categories `programming`, `dad` and `animals`. The implementing agent writes them.

## Non-goals
- Publishing to npm
- Remembering which jokes were already shown
- Adding your own jokes
- Colours or other terminal styling
- Languages other than English
- Windows support
- Jokes from an API or an AI model

## Constraints
- TypeScript on Node.js.
- Works offline, with no keys or accounts.
- Throwaway test: prefer the simplest option wherever there is a choice.
- Private GitHub repository.

## Name
- Project name: Joke CLI
- Slug (repo name): `joke-cli`
- Command: `joke`

## Open questions for 01
- How the command is run from the repo folder (build and link, or a package script).
- How arguments are parsed: Node's built-in parser or a library.
- How tests make the random choice predictable.
- Which tools `check` uses for lint, types and tests.
