-- lua/config/options.lua

local opt = vim.opt

-- Indentation, clipboard, etc.
opt.expandtab = true
opt.tabstop = 2
opt.shiftwidth = 2
opt.autoindent = true

vim.filetype.add({ extension = { agc = "agentica" } })

local filetype_indent = vim.api.nvim_create_augroup("FileTypeIndent", { clear = true })

vim.api.nvim_create_autocmd("FileType", {
  group = filetype_indent,
  pattern = "python",
  callback = function()
    vim.opt_local.tabstop = 4
    vim.opt_local.shiftwidth = 4
  end,
})

vim.api.nvim_create_autocmd("FileType", {
  group = filetype_indent,
  pattern = { "html", "javascript", "ruby" },
  callback = function()
    vim.opt_local.tabstop = 2
    vim.opt_local.shiftwidth = 2
    vim.opt_local.softtabstop = 2
  end,
})

function _G.agentica_indent()
  local lnum = vim.v.lnum
  local prev = vim.fn.prevnonblank(lnum - 1)
  if prev == 0 then
    return 0
  end
  local sw = vim.fn.shiftwidth()
  local ind = vim.fn.indent(prev)
  local prev_line = vim.fn.getline(prev):gsub("%s+#.*$", ""):gsub("%s+$", "")
  local prev_head = prev_line:match("^%s*(%a+)")
  local openers = {
    def = true, struct = true, enum = true, ["if"] = true, elsif = true,
    ["else"] = true, ["while"] = true, ["for"] = true, case = true,
  }
  if (openers[prev_head] or prev_line:match("%f[%w]do$") or prev_line:match("%f[%w]do%s*|[^|]*|$")
      or prev_line:match("%->$")) and not prev_line:match("%f[%w]end$") then
    ind = ind + sw
  end
  local cur_head = vim.fn.getline(lnum):match("^%s*(%a+)")
  if cur_head == "end" or cur_head == "elsif" or cur_head == "else" then
    ind = ind - sw
  end
  return math.max(ind, 0)
end

vim.api.nvim_create_autocmd("FileType", {
  group = filetype_indent,
  pattern = "agentica",
  callback = function()
    vim.opt_local.commentstring = "# %s"
    vim.opt_local.comments = ":##,:#"
    vim.opt_local.indentexpr = "v:lua.agentica_indent()"
    vim.opt_local.indentkeys = "0{,0},0),0],!^F,o,O,e,=end,=elsif,=else"
  end,
})

opt.spell = true
opt.spelllang = { "en_us" }
opt.mouse = "a"
opt.clipboard:append("unnamedplus")
opt.autoread = true

vim.api.nvim_create_autocmd("FocusGained", {
  callback = function()
    vim.cmd.checktime()
  end,
})

-- Terminal colors
if vim.fn.has("termguicolors") == 1 then
  opt.termguicolors = true
end

-- Completion options
opt.completeopt = { "menu", "menuone", "noselect" }
opt.shortmess:append("c")

vim.cmd("colorscheme vim")

require 'colorizer'.setup()

-- --- Additional Configs ---

-- Close preview window on completion
vim.api.nvim_create_autocmd("CompleteDone", {
  callback = function()
    vim.cmd("pclose!")
  end,
})

vim.api.nvim_create_autocmd("VimEnter", {
  callback = function()
    vim.api.nvim_set_hl(0, "Pmenu", {
      bg = "#888888",
      fg = "#222222",
    })
    vim.api.nvim_set_hl(0, "WhichKeyNormal", { bg = "#1c1c1c" })
    vim.api.nvim_set_hl(0, "WhichKeyBorder", { fg = "#5f87af", bg = "#1c1c1c" })
  end,
})

local has_treesitter, treesitter = pcall(require, "nvim-treesitter")

if has_treesitter then
  local languages = {
    "python",
    "elixir",
    "vim",
    "vimdoc",
    "vue",
    "lua",
    "markdown",
    "markdown_inline",
  }

  if type(treesitter.install) == "function" then
    vim.api.nvim_create_autocmd("User", {
      pattern = "TSUpdate",
      callback = function()
        require("nvim-treesitter.parsers").agentica = {
          install_info = {
            url = "https://github.com/agentica-lang/tree-sitter-agentica",
            branch = "master",
            queries = "queries",
          },
        }
      end,
    })

    treesitter.setup({
      install_dir = vim.fn.stdpath("data") .. "/site",
    })

    local treesitter_highlight = vim.api.nvim_create_augroup("TreesitterHighlight", { clear = true })

    vim.api.nvim_create_autocmd("FileType", {
      group = treesitter_highlight,
      pattern = "*",
      callback = function(args)
        pcall(vim.treesitter.start, args.buf)
      end,
    })
  else
    require("nvim-treesitter.configs").setup({
      ensure_installed = languages,
      sync_install = true,
      auto_install = true,
      highlight = {
        enable = true,
        additional_vim_regex_highlighting = false,
      },
      incremental_selection = {
        enable = true,
        keymaps = {
          init_selection = "gnn",
          node_incremental = "grn",
          scope_incremental = "grc",
          node_decremental = "grm",
        },
      },
    })
  end
end

-- -- Job callbacks
-- local function on_event(job_id, data, event)
--   local shell = vim.o.shell
--   local str = ""
--   if event == "stdout" then
--     str = shell .. " stdout: " .. table.concat(data, " ")
--   elseif event == "stderr" then
--     str = shell .. " stderr: " .. table.concat(data, " ")
--   else
--     str = shell .. " exited"
--   end
--   vim.api.nvim_echo({ { string.format("%s: %s", event, vim.inspect(data)), "None" } }, false, {})
-- end
--
-- _G.job_callbacks = {
--   on_stdout = on_event,
--   on_stderr = on_event,
--   on_exit   = on_event,
-- }

-- -- airline config
-- vim.g.airline_powerline_fonts = 1
-- vim.cmd("autocmd VimEnter * AirlineTheme dark")
--
-- -- Add highlight settings
-- vim.api.nvim_create_autocmd("VimEnter", {
--   callback = function()
--     vim.api.nvim_set_hl(0, "Pmenu", {
--       bg = "#888888",
--       fg = "#222222",
--     })
--     vim.api.nvim_set_hl(0, "CocErrorSign", {
--       fg = "#f1f1f1",
--     })
--   end,
-- })
--
--
-- -- Global promptline symbols
-- vim.g.promptline_symbols = {
--   left       = "",
--   left_alt   = ">",
--   dir_sep    = " / ",
--   truncation = "...",
--   vcs_branch = "",
--   space      = " ",
-- }
