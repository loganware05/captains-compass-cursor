#!/usr/bin/env bash
# install.sh — Install Captain's Compass workflow package into a product Git repository.
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: install.sh [--force] <target-repo-path>
       install.sh --with-cooperative PRODUCT | --cooperative-only PRODUCT

Cooperative guidance is optional. Only explicit kit commands manage the offline
kit. See docs/PRODUCT_ONBOARDING.md for prerequisites and removal.

Install NorthStar (Captain's Compass) workflow package into a product Git
repository: .cursor Skills/rules/agents, memory doc templates (if missing),
and .agent layout.

Does NOT copy control-repo scripts/ (northstar, doctor, Learning Loop runners).
Run those from the control repo with --repo pointed at the product checkout.
See docs/INDEX.md and docs/PRODUCT_ONBOARDING.md.

Options:
  --force   Overwrite existing .cursor workflow files (memory docs still skip-if-exists)
  -h, --help  Show this help

Example:
  ./scripts/install.sh ~/Projects/my-app
USAGE
}

# Dispatch before ordinary parsing or any product checks.
for arg in "$@"; do
  case "$arg" in
    --*cooperative*)
      script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
      exec python3 -I -B -S "$script_dir/cooperative_kit.py" install "$@"
      ;;
  esac
done

FORCE=0
TARGET=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --force)
      FORCE=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    -*)
      echo "error: unknown option: $1" >&2
      usage >&2
      exit 1
      ;;
    *)
      if [[ -n "$TARGET" ]]; then
        echo "error: unexpected argument: $1" >&2
        usage >&2
        exit 1
      fi
      TARGET="$1"
      shift
      ;;
  esac
done

if [[ -z "$TARGET" ]]; then
  echo "error: target repository path is required" >&2
  usage >&2
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_ROOT="$(cd "$SCRIPT_DIR/.." && pwd -P)"
TARGET="$(cd "$TARGET" && pwd -P)"

TARGET_TOPLEVEL="$(git -C "$TARGET" rev-parse --show-toplevel 2>/dev/null || true)"
if [[ -z "$TARGET_TOPLEVEL" || "$(cd "$TARGET_TOPLEVEL" && pwd -P)" != "$TARGET" ]]; then
  echo "error: target is not a Git repository: $TARGET" >&2
  exit 1
fi

if [[ "$TARGET" == "$SOURCE_ROOT" ]]; then
  echo "error: refusing to install into the Captain's Compass control repository itself" >&2
  exit 1
fi

VERSION="$(tr -d '[:space:]' < "$SOURCE_ROOT/VERSION")"

DOC_FILES=(
  AGENTS.md
  PROJECT_CONTEXT.md
  IMPLEMENTATION_PLAN.md
  INTENT_PACK.md
  DECISIONS.md
  PROGRESS.md
  TESTING.md
  CHANGELOG.md
)

conflicts=()

check_conflict() {
  local path="$1"
  if [[ -e "$TARGET/$path" ]]; then
    conflicts+=("$path")
  fi
}

# Detect conflicts for top-level docs and .cursor package dirs
for f in "${DOC_FILES[@]}"; do
  check_conflict "$f"
done
check_conflict ".cursor/rules"
check_conflict ".cursor/skills"
check_conflict ".cursor/agents"
check_conflict ".cursor/hooks"
check_conflict ".cursor/hooks.json"

if [[ ${#conflicts[@]} -gt 0 && "$FORCE" -ne 1 ]]; then
  echo "error: refusing to overwrite existing workflow files (pass --force to overwrite):" >&2
  for c in "${conflicts[@]}"; do
    echo "  - $c" >&2
  done
  exit 1
fi

mkdir -p "$TARGET/.cursor" "$TARGET/.agent/evidence" "$TARGET/.agent/intent" "$TARGET/.agent/review" "$TARGET/.agent/budgets" "$TARGET/.agent/budgets/_templates" "$TARGET/.agent/budgets/private" "$TARGET/.agent/sessions" "$TARGET/.agent/sessions/private" "$TARGET/.agent/runs" "$TARGET/.agent/experience" "$TARGET/.agent/evaluations" "$TARGET/.agent/routing/proposals" "$TARGET/.agent/routing/applied" "$TARGET/.agent/agents/proficiency" "$TARGET/.agent/agents/promotions" "$TARGET/.agent/knowledge/items" "$TARGET/.agent/knowledge/ingest-log" "$TARGET/.agent/knowledge/procedures" "$TARGET/.agent/capabilities/compiled" "$TARGET/.agent/plans" "$TARGET/.agent/attempts"
# Ensure empty layout dirs stay in git for product installs
touch "$TARGET/.agent/attempts/.gitkeep"
touch "$TARGET/.agent/experience/.gitkeep" 2>/dev/null || true


# Copy Cursor package
cp -R "$SOURCE_ROOT/.cursor/rules" "$TARGET/.cursor/"
cp -R "$SOURCE_ROOT/.cursor/skills" "$TARGET/.cursor/"
cp -R "$SOURCE_ROOT/.cursor/agents" "$TARGET/.cursor/"

# Hooks (scripts + hooks.json)
if [[ -d "$SOURCE_ROOT/.cursor/hooks" ]]; then
  mkdir -p "$TARGET/.cursor/hooks"
  cp -R "$SOURCE_ROOT/.cursor/hooks/." "$TARGET/.cursor/hooks/"
  chmod +x "$TARGET/.cursor/hooks/"*.sh 2>/dev/null || true
fi
if [[ -f "$SOURCE_ROOT/.cursor/hooks.json" ]]; then
  cp "$SOURCE_ROOT/.cursor/hooks.json" "$TARGET/.cursor/hooks.json"
fi
if [[ -d "$SOURCE_ROOT/.cursor/commands" ]]; then
  mkdir -p "$TARGET/.cursor/commands"
  cp -R "$SOURCE_ROOT/.cursor/commands/." "$TARGET/.cursor/commands/"
fi

# Copy documentation templates only when missing (never clobber product memory on --force)
for f in "${DOC_FILES[@]}"; do
  if [[ -f "$TARGET/$f" ]]; then
    echo "keep: $f (already exists; not overwritten)"
  else
    cp "$SOURCE_ROOT/templates/docs/$f" "$TARGET/$f"
    echo "added: $f"
  fi
done


# Opt-in GitHub draft allowlist (M30) — skip-if-exists
if [[ -f "$SOURCE_ROOT/templates/agent/review/github-allowlist.yml" ]]; then
  if [[ -f "$TARGET/.agent/review/github-allowlist.yml" ]]; then
    echo "keep: .agent/review/github-allowlist.yml (already exists; not overwritten)"
  else
    mkdir -p "$TARGET/.agent/review"
    cp "$SOURCE_ROOT/templates/agent/review/github-allowlist.yml" "$TARGET/.agent/review/github-allowlist.yml"
    echo "added: .agent/review/github-allowlist.yml"
  fi
fi

# Opt-in Agentic Security ingest allowlist (M39) — skip-if-exists
if [[ -f "$SOURCE_ROOT/templates/agent/review/agentic-security-allowlist.yml" ]]; then
  if [[ -f "$TARGET/.agent/review/agentic-security-allowlist.yml" ]]; then
    echo "keep: .agent/review/agentic-security-allowlist.yml (already exists; not overwritten)"
  else
    mkdir -p "$TARGET/.agent/review"
    cp "$SOURCE_ROOT/templates/agent/review/agentic-security-allowlist.yml" "$TARGET/.agent/review/agentic-security-allowlist.yml"
    echo "added: .agent/review/agentic-security-allowlist.yml"
  fi
fi

# Thin Claude Code adapter — only when missing (never overwrite customized CLAUDE.md)
if [[ -f "$SOURCE_ROOT/templates/docs/CLAUDE.md" ]]; then
  if [[ -f "$TARGET/CLAUDE.md" ]]; then
    echo "keep: CLAUDE.md (already exists; not overwritten)"
  else
    cp "$SOURCE_ROOT/templates/docs/CLAUDE.md" "$TARGET/CLAUDE.md"
    echo "added: CLAUDE.md"
  fi
fi

# Optional guidance docs (install when missing; do not clobber)
mkdir -p "$TARGET/docs"
for f in EVIDENCE_MATRIX.md; do
  if [[ -f "$SOURCE_ROOT/docs/$f" ]]; then
    if [[ -f "$TARGET/docs/$f" ]]; then
      echo "keep: docs/$f (already exists; not overwritten)"
    else
      cp "$SOURCE_ROOT/docs/$f" "$TARGET/docs/$f"
      echo "added: docs/$f"
    fi
  fi
done
# Product-scoped INDEX (not control docs/INDEX.md — avoids broken relative links)
if [[ -f "$SOURCE_ROOT/templates/docs/INDEX.md" ]]; then
  if [[ -f "$TARGET/docs/INDEX.md" ]]; then
    echo "keep: docs/INDEX.md (already exists; not overwritten)"
  else
    cp "$SOURCE_ROOT/templates/docs/INDEX.md" "$TARGET/docs/INDEX.md"
    echo "added: docs/INDEX.md"
  fi
fi
if [[ -f "$SOURCE_ROOT/docs/integrations/code-reviewer.md" ]]; then
  mkdir -p "$TARGET/docs/integrations"
  if [[ -f "$TARGET/docs/integrations/code-reviewer.md" ]]; then
    echo "keep: docs/integrations/code-reviewer.md (already exists; not overwritten)"
  else
    cp "$SOURCE_ROOT/docs/integrations/code-reviewer.md" "$TARGET/docs/integrations/code-reviewer.md"
    echo "added: docs/integrations/code-reviewer.md"
  fi
fi
if [[ -f "$SOURCE_ROOT/docs/integrations/multi-runtime-agents.md" ]]; then
  mkdir -p "$TARGET/docs/integrations"
  if [[ -f "$TARGET/docs/integrations/multi-runtime-agents.md" ]]; then
    echo "keep: docs/integrations/multi-runtime-agents.md (already exists; not overwritten)"
  else
    cp "$SOURCE_ROOT/docs/integrations/multi-runtime-agents.md" "$TARGET/docs/integrations/multi-runtime-agents.md"
    echo "added: docs/integrations/multi-runtime-agents.md"
  fi
fi
if [[ -f "$SOURCE_ROOT/docs/integrations/technology-intelligence.md" ]]; then
  mkdir -p "$TARGET/docs/integrations"
  if [[ -f "$TARGET/docs/integrations/technology-intelligence.md" ]]; then
    echo "keep: docs/integrations/technology-intelligence.md (already exists; not overwritten)"
  else
    cp "$SOURCE_ROOT/docs/integrations/technology-intelligence.md" "$TARGET/docs/integrations/technology-intelligence.md"
    echo "added: docs/integrations/technology-intelligence.md"
  fi
fi

# Budget templates (refreshable; live ledgers under .agent/budgets/ are product-owned)
if [[ -d "$SOURCE_ROOT/templates/agent" ]]; then
  mkdir -p "$TARGET/.agent/budgets/_templates" "$TARGET/.agent/sessions/_templates"
  cp "$SOURCE_ROOT/templates/agent/"*.md "$TARGET/.agent/budgets/_templates/" 2>/dev/null || true
  if [[ -f "$SOURCE_ROOT/templates/agent/SESSION_NOTE.md" ]]; then
    cp "$SOURCE_ROOT/templates/agent/SESSION_NOTE.md" "$TARGET/.agent/sessions/_templates/"
  fi
fi

# Copy ignore helpers if missing
if [[ ! -f "$TARGET/.cursorignore" ]]; then
  cp "$SOURCE_ROOT/.cursorignore" "$TARGET/.cursorignore"
fi

# Ensure .gitignore has agent evidence entries
GITIGNORE="$TARGET/.gitignore"
touch "$GITIGNORE"
ensure_gitignore_line() {
  local line="$1"
  if ! grep -qxF "$line" "$GITIGNORE" 2>/dev/null; then
    echo "$line" >> "$GITIGNORE"
  fi
}

if ! grep -q "Captain's Compass" "$GITIGNORE" 2>/dev/null; then
  {
    echo ""
    echo "# Captain's Compass"
    echo ".agent/evidence/private/"
    echo ".agent/budgets/private/"
    echo ".agent/sessions/private/"
    echo ".agent/runs/"
    echo ".agent/compass-skip.env"
    echo ".env"
    echo ".env.*"
    echo "!.env.example"
  } >> "$GITIGNORE"
else
  ensure_gitignore_line ".agent/evidence/private/"
  ensure_gitignore_line ".agent/budgets/private/"
  ensure_gitignore_line ".agent/sessions/private/"
  ensure_gitignore_line ".agent/runs/"
  ensure_gitignore_line ".agent/compass-skip.env"
fi

# Product checkouts do not contain control scripts/. Rewrite operator docs and
# Skills that still say "./scripts/…" so agents run them from $CONTROL instead.
rewrite_control_script_refs() {
  local root="$1"
  local f
  while IFS= read -r -d '' f; do
    # Only touch files that still use bare ./scripts/ (idempotent).
    if grep -q '\./scripts/' "$f" 2>/dev/null; then
      # Prefer portable in-place edit (GNU/BSD sed differ on -i).
      local tmp
      tmp="$(mktemp)"
      sed 's|\./scripts/|$CONTROL/scripts/|g' "$f" > "$tmp"
      mv "$tmp" "$f"
    fi
  done < <(
    find "$root/.cursor/skills" "$root/.cursor/agents" "$root/.cursor/commands" \
      "$root/docs/integrations" \
      -type f \( -name '*.md' -o -name '*.mdc' \) -print0 2>/dev/null || true
  )
}

rewrite_control_script_refs "$TARGET"

# Record installed version
mkdir -p "$TARGET/.agent"
echo "$VERSION" > "$TARGET/.agent/COMPASS_VERSION"

cat <<EOF

NorthStar / Captain's Compass v${VERSION} installed into:
  $TARGET

Next steps:
  1. Fill in PROJECT_CONTEXT.md for this product.
  2. Open the repository in Cursor.
  3. Ask the First Mate to follow AGENTS.md for your next change.
  4. Expect IMPLEMENTATION_PLAN.md to reach AWAITING APPROVAL before product code changes.
  5. Run Learning Loop / Code Reviewer from the CONTROL repo:
       <control>/scripts/northstar help
       <control>/scripts/northstar review --repo $TARGET

Control scripts/ were NOT copied (by design). See docs/INDEX.md.

Do not install into critical production repos until you have validated the workflow in a disposable sandbox.

Note: --force refreshes .cursor rules/skills/agents/hooks but does not overwrite existing
product memory docs (PROJECT_CONTEXT.md, IMPLEMENTATION_PLAN.md, INTENT_PACK.md, etc.).
Intent packs (M29) are review evidence only and never originate Captain approval.
EOF
