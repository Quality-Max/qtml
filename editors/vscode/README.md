# QTML for Visual Studio Code

Syntax highlighting and language support for [QTML](https://github.com/Quality-Max/qtml) (Quality Testing Meta Language).

## Features

- Syntax highlighting for `.qtml` files
- Bracket matching and auto-closing
- Code folding for `{...}` blocks
- Comment toggling (`#` line comments, `/* */` block comments)

### Highlighted constructs

- Version declarations (`QTML/1.0`)
- Annotations (`@app(...)`, `@version(...)`, `@tags(...)`)
- Block keywords (`contract`, `context`, `persona`, `intent`, `constraints`, ...)
- Gherkin-style keywords (`given`, `when`, `then`, `describe`, `requires`)
- Expression operators (`AND`, `OR`, `NOT`, `THEN`, `WITHIN`, `CONTAINS`, `MATCHES`)
- Intent types (`e2e`, `api`, `performance`, `security`, `accessibility`, ...)
- Enum values (risk levels, auth types, environments, healing strategies)
- Domain prefixes (`web.`, `api.`, `perf.`, `a11y.`, `sec.`, ...)
- Strings with `{interpolation}` support
- Durations (`3s`, `500ms`, `2m`) and numbers
- Mandatory constraint markers (`!`)

## Installation

### From VSIX (local install)

1. Package the extension:
   ```bash
   cd editors/vscode
   npx @vscode/vsce package
   ```

2. Install the `.vsix` file in VS Code:
   ```
   code --install-extension qtml-0.1.0.vsix
   ```

### Development

1. Open `editors/vscode/` in VS Code
2. Press `F5` to launch an Extension Development Host
3. Open any `.qtml` file from the `examples/` directory

## License

Apache 2.0 — see [LICENSE](../../LICENSE).
