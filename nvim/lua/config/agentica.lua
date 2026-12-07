-- Agentica tree-sitter grammar from a local checkout at $AGENTICA_TS_GRAMMAR.
--
-- The parser is compiled with `cc` instead of nvim-treesitter's installer, which
-- needs the tree-sitter CLI on PATH. It goes to <data>/site/parser and the
-- queries are linked into <data>/site/queries/agentica; both are on the
-- runtimepath, so the FileType autocmd in options.lua starts highlighting.
-- The parser is rebuilt whenever a file in the grammar's src/ is newer.

local repo = vim.env.AGENTICA_TS_GRAMMAR
if not repo or vim.fn.isdirectory(repo) == 0 then
  return
end

local site = vim.fn.stdpath("data") .. "/site"
local parser = site .. "/parser/agentica.so"
local queries = site .. "/queries/agentica"
local sources = { repo .. "/src/parser.c", repo .. "/src/scanner.c" }

local function mtime(path)
  local stat = vim.uv.fs_stat(path)
  return stat and stat.mtime.sec or 0
end

if not vim.uv.fs_lstat(queries) then
  vim.fn.mkdir(site .. "/queries", "p")
  vim.uv.fs_symlink(repo .. "/queries", queries)
end

local built = mtime(parser)
local stale = built == 0
for _, src in ipairs(sources) do
  stale = stale or mtime(src) > built
end

if stale and vim.fn.executable("cc") == 1 then
  vim.fn.mkdir(site .. "/parser", "p")
  -- Write to a temp file and rename, so a running Neovim never loads a half-written .so.
  local tmp = parser .. ".tmp"
  local cmd = { "cc", "-o", tmp, "-shared", "-fPIC", "-O2", "-I", repo .. "/src" }
  vim.list_extend(cmd, sources)
  vim.system(cmd, {}, vim.schedule_wrap(function(res)
    if res.code ~= 0 then
      vim.notify("agentica parser build failed:\n" .. res.stderr, vim.log.levels.ERROR)
      return
    end
    vim.uv.fs_rename(tmp, parser)
    vim.notify("agentica tree-sitter parser built; reopen .agc buffers to highlight")
  end))
end
