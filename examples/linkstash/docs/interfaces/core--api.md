# Interface: core::store

## Provided by: core
## Consumed by: api
## Contract version: 1

## Data Types

### Record
- `id`: str — unique identifier
- `url`: str — the bookmarked URL
- `title`: str — human-readable title
- `created_at`: str — ISO timestamp

## Functions

### `save(url: str, title: str) -> Record`
- Persist a new bookmark and return the created Record.
- Side-effects: writes to the store.

### `search(text: str) -> list[Record]`
- Return all bookmarks whose title or url contains `text` (case-insensitive).
- Idempotent: yes. Side-effects: none.

### `get(id: str) -> Record`
- Fetch a single bookmark by id. Raises KeyError if absent.

### `ping() -> bool`
- Health check. Returns True if the store is ready.

## Stub Specification
- `save()` returns a Record with a random id.
- `search()` returns an empty list.
- `get()` returns a placeholder Record.
- `ping()` returns True.
- No persistence — in-memory only.
