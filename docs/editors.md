# Editor support

`kcs lsp` is a language server (JSON-RPC over stdio, full-document sync). It reports compiler errors and warnings as diagnostics on open/change, and offers completion (keywords, builtins, declarations in the file and its imports), go to definition, hover, document symbols and formatting (`kcs fmt`). Linux and macOS only.

**VS Code** (any generic LSP client extension): command `kcs`, arguments `lsp`, file pattern `*.kc`.
**Neovim:**
```lua
vim.api.nvim_create_autocmd("FileType", { pattern = "kc", callback = function()
  vim.lsp.start({ name = "kcs", cmd = { "kcs", "lsp" }, root_dir = vim.fn.getcwd() })
end })
vim.filetype.add({ extension = { kc = "kc" } })
```
**Helix** (`languages.toml`): `[language-server.kcs]` `command = "kcs"`, `args = ["lsp"]`; `[[language]]` `name = "kc"`, `scope = "source.kc"`, `file-types = ["kc"]`, `language-servers = ["kcs"]`.

Formatter: `kcs fmt file.kc` (`--check`, `--stdout`). Linter: `kcs lint file.kc` (rules L001-L007, `--max-line=N`).
Diagnostics run the compiler on a temporary copy next to the file, so imports resolve as in a normal build.
