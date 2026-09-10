# QTML interchange v1 (package 0.1.2)

The specification draft is `spec/QTML-v0.1.md`; the text header remains `QTML/1.0`. Package version 0.1.2 is an implementation release, not a new language major. The canonical implementation is Quality-Max/qtml. Platform case storage and execution policy belong to consumers.

## API and transport contract

Use `qtml.interchange.decode(source)` to obtain `(QTMLDocument, transport)` and `encode(document, transport)` to export. Inputs are source text, never implicit filesystem paths. `decode` rejects unknown required fields/blocks and malformed syntax instead of silently discarding them. Errors are bounded messages with line numbers where available; there is no complete AST source map or guaranteed column/end range.

`encode` uses legacy text only when generation followed by strict decoding produces exactly the same AST. Otherwise it emits an explicit JSON transport. `export_format(source)` identifies `qtml-text` / `text/plain` / `.qtml` or `qtml-json` / `application/json` / `.qtml.json`. Do not save JSON under a legacy text extension or send it to an old text-only formatter.

```json
{
  "schema": "qtml-interchange/1",
  "profile": "qtml/1.0",
  "required_features": ["context", "constraints"],
  "extensions": {"vendor.example": {"note": "optional, retained only"}},
  "document": {"version": "1.0", "contracts": []}
}
```

`document` is the package's JSON AST. Supported feature labels are `context`, `contracts`, `constraints`, `variations`, `metadata`, and `assertions`; these negotiate preservation, not execution capabilities. Unknown schema/profile/version, required features, top-level fields, and unknown AST fields are rejected. Optional vendor data belongs in `extensions` (an object), annotations, or explicit model `extra` fields. Duplicate JSON keys and nonfinite numbers are rejected. Mobile `qtml-mobile/1` requires its separate mobile reader.

## Compatibility matrix

| Surface | Supported / preserved | Limit |
| --- | --- | --- |
| New `interchange.decode/encode` | All modeled document/contract/intent fields, all contracts, Context, constraints, variations, annotations, imports, discovers, personas, fixtures, extensions | Preservation only; no execution, fetching, authorization or security enforcement |
| Strict legacy text input | Line-oriented modeled blocks, scalar Context extensions, assertions, constraints, expanded variations (including THEN/AND/OR continuation lines), shorthand variations with their `name(argument)` input kept verbatim, and inline fixture `data: [ … ]` rows | Rejects unknown fields/blocks, duplicate singleton fields/blocks, malformed headers/delimiters and unsupported required features. Every shipped `examples/*.qtml` file decodes and round-trips |
| Constructs the text grammar cannot express faithfully | JSON AST transport, including nested annotation values | Multi-line expression literals (an object spread over several lines inside `when:`) must continue with THEN/AND/OR lines or use JSON; the spec's `deploy { … }` Context block is not modeled in 0.1.x and is rejected rather than folded into Context scalars |
| Legacy `qtml.parse/generate`, CLI and bundled editor/LSP | Existing text APIs remain available; quoted comments/delimiters and contract tag parsing corrected | These old APIs are not the strict lossless interchange API. Legacy parser can ignore unknown syntax; generator/formatter can omit unsupported fields. Do not use as an archival roundtrip |
| Mobile `qtml-mobile/1` | Read through a consumer's existing mobile flow reader | Not a web QTML AST; no implicit cross-profile conversion |

Text is line-oriented: braces/brackets delimiting blocks occupy their own closing lines; each field occupies one line. Use JSON for structured/ambiguous values unsupported by the legacy grammar. Comments and indentation are not preserved, but literal quoted assertion contents are. Package `validate` separately checks semantic correctness (including dependencies); decoding alone is not validation or permission to execute.

## Semantic identity and migration

`identities(document, transport)` returns `qtml-semantic/1:sha256:<hex>` plus unchanged legacy `contract_hash` and `content_hash` aliases. The digest is UTF-8 SHA-256 over sorted-key compact JSON with defaults from the modeled AST. Every modeled field contributes, including all contracts, Context, assertions, constraints, variations, metadata and optional transport extensions. It deliberately errs toward invalidating identity when metadata changes.

AST list order and expression contents are significant. Whitespace between grammar tokens, indentation and comments are insignificant after parsing. Absent and empty transport are equivalent; required-feature labels are deduplicated and sorted. With nonempty transport the hash input is `{ "document": <AST>, ...transport }`; without transport it is the AST itself. Versioning makes this distinction explicit and stable.

`matches_identity` permits read lookup using either the versioned digest or legacy aliases. Do not overwrite old stored hashes or reinterpret them as strong semantic equality: old hashes omit constraints and other semantics. A digest or matching legacy alias never grants access, authorizes tool use, or proves generated code is equivalent to intent.

## Consumer/editor integration

Consumers must pin package 0.1.2 or later for this API and retain transport alongside AST fields. Older consumers remain text-only; negotiate before sending JSON. Preserve unknown optional extensions, reject unknown required features, and keep execution support distinct from storage support. Editors may use returned line errors when present but must not fabricate column ranges or assume complete source maps. Model-assisted generation is an application concern, not a deterministic compiler supplied by this package.

Legacy `qtml.parse` reports every syntax failure as `QTMLParseError` (never a bare `ValueError`), which is what the CLI and LSP catch.

The versioned corpus in `tests/fixtures/v1`, the shipped `examples/`, and `tests/test_interchange.py` covers legacy/multicontract/Context/constraints/variations/extensions, malformed negotiation, digest mutation and legacy lookup. Consumers must additionally test their real persistence boundaries.
