---
paths:
  - "**/*.ts"
  - "**/*.tsx"
  - "**/*.js"
  - "**/*.jsx"
---

# React + TypeScript Implementation Rules

> Read when implementing frontend code. Lists only rules whose violation causes a runtime bug or a maintenance problem.

## Hooks

- Call hooks only at the top level — never inside a condition, a loop, or a nested function.
- Call hooks only from a React function component or a custom hook.
- A custom hook's name always starts with `use`.
- When editing a `useEffect` dependency array, preventing an infinite loop comes first:
  - Never add a function, method, or callback to the array (a new reference every render → infinite loop).
  - Never clear the existing array and refill it — keep what is there and add or remove only what is needed.
  - Listing every dependency is not required.
- A `useEffect` that needs cleanup always returns a cleanup function (timers, subscriptions, `AbortController`).

## Immutability

- Never mutate state — always create a new reference.
  - Arrays: use `[...arr]`, `.map()`, `.filter()` — never `.push()`, `.splice()`, `.sort()` on state.
  - Objects: use `{ ...obj }` — never `obj.key = value` on state.
- When updating nested state, spread at every level.

## Rendering

> React basics. Solve a re-render problem with the structural fixes in this section first, not with memoization hooks.

- A list key is stable and unique — never use the array index as the key in a list that can reorder.
- Isolate what renders — split a frequently changing child into its own component so it does not re-render its parent.
- Keep state close to where it is used — do not lift it higher than needed and re-render the whole subtree.
- Derive any value that can be computed during render — never sync state through `useEffect`.

## Component Patterns

- Handle event-driven logic in the event handler — do not overuse `useEffect`.
- When props drill more than two levels, use context or composition.
- A closure, helper, or type used in exactly one place stays inline — do not name, document, or test it on its own. Exceptions: a props `interface` (the component's public contract) and an event handler whose name says what the action means (`handleSubmit`).

## Memoization

- Add `useMemo` / `useCallback` / `React.memo` **only when the user explicitly asks** — never pre-emptively without a measurement.
- Try the structural fixes in "Rendering" above first. Memoization is the last resort.
- Never pass an object, array, or function created anew on every render to a memoized child.

## TypeScript

- No `any` — use `unknown` and narrow it with a type guard.
- Define component props with an `interface` — avoid inline types.
- Type event handlers with React's types (`React.ChangeEvent<HTMLInputElement>` and so on).
- Represent state as a union with a discriminated union.
- Keep `as` assertions to a minimum — prefer inference or a type guard.
- Put a guarantee in the type, not in a re-check. Do not verify the result of an operation that just ran (`map.set` then `map.has`, `arr.push` then `arr.length > 0`, `trim()` then a length check). When later code relies on a property (sorted, non-empty, validated), return a type that carries it — a branded type or a discriminated union — or drop the check.
- No untyped side channels. Do not add a bag parameter or return value (`extra?: Record<string, unknown>`, `meta`, `[data, { tookMs }]`) to carry what the real API lacks. A value that matters becomes a named, typed field. A value that does not is removed. `Record<string, unknown>` passes the `any` rule and is still banned for this.

## Structured Formats

- Parse and build structured text with the standard API, never with a regex or string concatenation: `JSON.parse` / `JSON.stringify`, `URL`, `URLSearchParams`, `DOMParser`, `Intl.DateTimeFormat` / `Intl.NumberFormat`. Hand-rolled escaping with chained `.replace()` counts too.
- Needing a regex on structured data usually means the data arrived in the wrong shape. Fix the place that produces it first.
