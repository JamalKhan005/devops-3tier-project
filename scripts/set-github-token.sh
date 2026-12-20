#!/usr/bin/env bash
# Stores a GitHub token (typed by YOU, hidden input) in the encrypted Ansible vault so Jenkins can call
# the GitHub API with 5000 requests/hour instead of 60. Needs only read access to this public repo
# (a fine-grained token with "Public repositories (read-only)" is enough). Nothing is echoed or committed.
set -euo pipefail
cd "$(dirname "$0")/../ansible"
VAULT=group_vars/all/vault.yml
read -rsp "GitHub token (hidden): " T; echo
[ -n "$T" ] || { echo "empty - aborted"; exit 1; }
NEW=$( { ansible-vault view "$VAULT" | grep -v '^vault_github_token:'; printf 'vault_github_token: "%s"\n' "$T"; } )
printf '%s\n' "$NEW" | ansible-vault encrypt --output "$VAULT" - >/dev/null
echo "Saved to $VAULT. Now run: cd ansible && ansible-playbook site.yml --limit ci"
