#!/usr/bin/env bash
# release.sh — create and push a versioned release tag
# Usage: ./scripts/release.sh v1.4.2
set -euo pipefail

VERSION=${1:-}
if [[ -z "$VERSION" ]]; then
  echo "Usage: $0 <version>   e.g. $0 v1.4.2"
  exit 1
fi

echo "==> Running tests..."
pytest tests/ -q --tb=short

echo "==> Bumping version to $VERSION in pyproject.toml"
sed -i '' "s/^version = .*/version = \"${VERSION#v}\"/" pyproject.toml

echo "==> Committing version bump"
git add pyproject.toml
git commit -m "chore: release $VERSION"

echo "==> Tagging $VERSION"
git tag -a "$VERSION" -m "Release $VERSION"

echo "==> Pushing tag to origin"
git push origin main
git push origin "$VERSION"

echo ""
echo "Release $VERSION triggered!"
echo "Monitor deploy: https://github.com/novapay-eng/novapay-api/actions"
echo "Slack: #deployments"
