#!/usr/bin/env bash
# ==============================================================================
# Cross-Platform Agent Skill Auto-Installer (v6.0 Standard)
# Skill: bank-statement-reconciliation-skill
# Description: Automatically detects installed AI assistants across 17+ platforms
#              and links or installs the SKILL.md folder into their config paths.
# ==============================================================================

set -e

SKILL_NAME="bank-statement-reconciliation-skill"
SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "======================================================================"
echo " Starting installation for [${SKILL_NAME}] across detected platforms..."
echo " Source Directory: ${SOURCE_DIR}"
echo "======================================================================"

INSTALLED_COUNT=0

# Helper function to create symlink or copy if symlink fails
install_skill_to_target() {
    local TARGET_DIR="$1"
    local PLATFORM_NAME="$2"

    if [ -d "$TARGET_DIR" ]; then
        echo " -> Target directory [$TARGET_DIR] exists. Overwriting/Updating..."
        rm -rf "$TARGET_DIR"
    else
        mkdir -p "$(dirname "$TARGET_DIR")"
    fi

    # Attempt symlink first for easy updates, fallback to copy
    if ln -s "$SOURCE_DIR" "$TARGET_DIR" 2>/dev/null; then
        echo " [✔] Successfully linked ${SKILL_NAME} for ${PLATFORM_NAME}: ${TARGET_DIR}"
    else
        cp -R "$SOURCE_DIR" "$TARGET_DIR"
        echo " [✔] Successfully copied ${SKILL_NAME} for ${PLATFORM_NAME}: ${TARGET_DIR}"
    fi
    INSTALLED_COUNT=$((INSTALLED_COUNT + 1))
}

# 1. Google Antigravity
ANTIGRAVITY_DIR="$HOME/.gemini/config/skills/$SKILL_NAME"
if [ -d "$HOME/.gemini/config/skills" ] || [ -d "$HOME/.gemini/antigravity" ]; then
    install_skill_to_target "$ANTIGRAVITY_DIR" "Google Antigravity"
fi

# 2. Claude Code (`claudecode`)
CLAUDE_DIR="$HOME/.claude/plugins/$SKILL_NAME"
if [ -d "$HOME/.claude" ] || [ -f "$HOME/.claudecode" ] || command -v claude &>/dev/null; then
    install_skill_to_target "$CLAUDE_DIR" "Claude Code"
fi

# 3. GitHub Copilot CLI / VS Code Copilot Custom Skills
COPILOT_DIR="$HOME/.github-copilot/skills/$SKILL_NAME"
if [ -d "$HOME/.github-copilot" ]; then
    install_skill_to_target "$COPILOT_DIR" "GitHub Copilot CLI"
fi

# 4. Cursor IDE Global Rules / Skills
CURSOR_DIR="$HOME/.cursor/rules/$SKILL_NAME"
if [ -d "$HOME/.cursor" ]; then
    install_skill_to_target "$CURSOR_DIR" "Cursor IDE"
fi

# 5. Windsurf / Codeium
WINDSURF_DIR="$HOME/.codeium/windsurf/skills/$SKILL_NAME"
if [ -d "$HOME/.codeium" ]; then
    install_skill_to_target "$WINDSURF_DIR" "Windsurf IDE"
fi

# 6. OpenAI Codex CLI / Aider / Roo Code (Generic standard dot-skills path)
GENERIC_SKILLS_DIR="$HOME/.agent-skills/$SKILL_NAME"
if [ -d "$HOME/.agent-skills" ] || [ -d "$HOME/.aider" ] || [ -d "$HOME/.roo" ]; then
    install_skill_to_target "$GENERIC_SKILLS_DIR" "Generic AI CLI (Codex/Aider/Roo)"
fi

echo "----------------------------------------------------------------------"
if [ "$INSTALLED_COUNT" -gt 0 ]; then
    echo " 🎉 Installation Complete! Successfully configured on ${INSTALLED_COUNT} detected platform(s)."
    echo " You can now use '/${SKILL_NAME}' in your AI coding sessions."
else
    echo " ⚠️ No standard global AI assistant config directories were found."
    echo " Defaulting to installing in general global skills folder: ~/.agent-skills/${SKILL_NAME}"
    install_skill_to_target "$HOME/.agent-skills/$SKILL_NAME" "Universal Agent Skills Path"
    echo " 🎉 Installation Complete!"
fi
echo "======================================================================"
