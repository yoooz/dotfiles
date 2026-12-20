#!/bin/bash

SCRIPT_DIR=$(
  cd $(dirname $0)
  pwd
)

ln -sf ${SCRIPT_DIR}/zshrc ${HOME}/.zshrc
mkdir -p ${HOME}/.config/herdr
ln -sf ${SCRIPT_DIR}/herdr/config.toml ${HOME}/.config/herdr/config.toml
mkdir -p "${HOME}/.config/herdr-app/mods" "${HOME}/.config/herdr-app/layouts"
for mod_dir in "${SCRIPT_DIR}"/herdr-app/mods/*/; do
  [ -d "$mod_dir" ] || continue
  ln -sfn "${mod_dir%/}" "${HOME}/.config/herdr-app/mods/$(basename "$mod_dir")"
done
for layout_file in "${SCRIPT_DIR}"/herdr-app/layouts/*.json; do
  [ -f "$layout_file" ] || continue
  ln -sfn "$layout_file" "${HOME}/.config/herdr-app/layouts/$(basename "$layout_file")"
done
python3 "${SCRIPT_DIR}/herdr-app/merge-keys.py" || exit 1
ln -sfn ${SCRIPT_DIR}/nvim ${HOME}/.config/nvim
ln -sf ${SCRIPT_DIR}/ideavimrc ${HOME}/.ideavimrc
ln -sf ${SCRIPT_DIR}/vimrc ${HOME}/.vimrc
if command -v lazygit >/dev/null 2>&1; then
  LAZYGIT_CONFIG_DIR=$(lazygit --print-config-dir) || exit 1
elif [[ "$(uname -s)" == "Darwin" ]]; then
  LAZYGIT_CONFIG_DIR="${HOME}/Library/Application Support/lazygit"
else
  LAZYGIT_CONFIG_DIR="${XDG_CONFIG_HOME:-${HOME}/.config}/lazygit"
fi
mkdir -p "${LAZYGIT_CONFIG_DIR}"
ln -sfn "${SCRIPT_DIR}/lazygit_config.yml" "${LAZYGIT_CONFIG_DIR}/config.yml"
mkdir -p "${HOME}/.claude" "${CODEX_HOME:-${HOME}/.codex}"
ln -sfn "${SCRIPT_DIR}/ai/AGENTS.md" "${HOME}/.claude/CLAUDE.md"
ln -sfn "${SCRIPT_DIR}/ai/AGENTS.md" "${CODEX_HOME:-${HOME}/.codex}/AGENTS.md"
# Git に保存する内容から Codex のローカルな projects だけを除外する。
git -C "${SCRIPT_DIR}" config --local filter.codex-config.clean 'python3 ai/codex/filter-config.py' || exit 1
git -C "${SCRIPT_DIR}" config --local filter.codex-config.required true || exit 1
codex_config="${CODEX_HOME:-${HOME}/.codex}/config.toml"
# デスクトップが保存した端末固有の独立ファイルを、別OSの設定で置き換えない。
if [ ! -e "$codex_config" ] || [ -L "$codex_config" ]; then
  ln -sfn "${SCRIPT_DIR}/ai/codex/config.toml" "$codex_config"
else
  printf 'Codex: 既存の独立した config.toml を保持: %s\n' "$codex_config"
fi
python3 "${SCRIPT_DIR}/ai/codex/install-rules.py" || exit 1
ln -sfn "${SCRIPT_DIR}/ai/claude/scripts" "${HOME}/.claude/scripts"
ln -sfn "${SCRIPT_DIR}/ai/claude/settings.json" "${HOME}/.claude/settings.json"
bash "${SCRIPT_DIR}/ai/antigravity/install.sh" || exit 1
ln -sf ${SCRIPT_DIR}/gitignore_global ~/.config/git/ignore
git config --global fetch.prune true
if [[ "$(uname -s)" == "Linux" ]] && command -v omarchy >/dev/null 2>&1; then
  mkdir -p "${HOME}/.config/omarchy"
  ln -sfn "${SCRIPT_DIR}/omarchy/shell.json" "${HOME}/.config/omarchy/shell.json"
  mkdir -p "${HOME}/.config/omarchy/plugins"
  for plugin_dir in "${SCRIPT_DIR}"/omarchy/plugins/*/; do
    [ -d "$plugin_dir" ] || continue
    ln -sfn "${plugin_dir%/}" "${HOME}/.config/omarchy/plugins/$(basename "$plugin_dir")"
  done
  mkdir -p "${HOME}/.config/hypr"
  ln -sfn "${SCRIPT_DIR}/hypr/monitors.lua" "${HOME}/.config/hypr/monitors.lua"
  ln -sfn "${SCRIPT_DIR}/hypr/input.lua" "${HOME}/.config/hypr/input.lua"
  ln -sfn "${SCRIPT_DIR}/hypr/bindings.lua" "${HOME}/.config/hypr/bindings.lua"
  ln -sfn "${SCRIPT_DIR}/hypr/autostart.lua" "${HOME}/.config/hypr/autostart.lua"
  mkdir -p "${HOME}/.config/xremap"
  ln -sfn "${SCRIPT_DIR}/xremap/config.yml" "${HOME}/.config/xremap/config.yml"
  mkdir -p "${HOME}/.local/bin"
  ln -sfn "${SCRIPT_DIR}/uim/config.scm" "${HOME}/.uim"
  ln -sfn "${SCRIPT_DIR}/uim/uim-fep" "${HOME}/.local/bin/uim-fep"
  mkdir -p "${HOME}/.config/ghostty"
  ln -sfn "${SCRIPT_DIR}/ghostty/config.omarchy" "${HOME}/.config/ghostty/config"
  mkdir -p "${HOME}/.config/systemd/user/app-com.mitchellh.ghostty.service.d"
  ln -sfn "${SCRIPT_DIR}/ghostty/systemd/override.conf" "${HOME}/.config/systemd/user/app-com.mitchellh.ghostty.service.d/override.conf"
else
  ln -sfn "${SCRIPT_DIR}/ghostty" "${HOME}/.config/ghostty"
fi
ln -sfn ${SCRIPT_DIR}/sketchybar ~/.config/sketchybar
ln -sfn ${SCRIPT_DIR}/aerospace ~/.config/aerospace

# 自作カスタムskillを個別に symlink。相談用以外は両エージェントで共有。
mkdir -p "${HOME}/.claude/skills" "${HOME}/.agents/skills" "${CODEX_HOME:-${HOME}/.codex}/skills"
for skill_dir in "${SCRIPT_DIR}"/skills/*/; do
  [ -f "${skill_dir}SKILL.md" ] || continue
  skill_name=$(basename "$skill_dir")
  if [ "$skill_name" != "ask-codex" ]; then
    ln -sfn "$skill_dir" "${HOME}/.agents/skills/$skill_name"
    ln -sfn "$skill_dir" "${CODEX_HOME:-${HOME}/.codex}/skills/$skill_name"
  fi
  if [ "$skill_name" != "ask-claude" ]; then
    ln -sfn "$skill_dir" "${HOME}/.claude/skills/$skill_name"
  fi
done
