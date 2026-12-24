#!/usr/bin/env bash
# Builds the site and replaces the gh-pages branch with it. That branch keeps no history.
set -euo pipefail
cd "$(dirname "$0")"
python3 build.py --root /elver-website/
touch dist/.nojekyll
export GIT_AUTHOR_NAME="Elver website" GIT_AUTHOR_EMAIL=noreply@github.com
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL=$GIT_AUTHOR_EMAIL
export GIT_INDEX_FILE="$(git rev-parse --absolute-git-dir)/publish-index"
rm -f "$GIT_INDEX_FILE"
git --work-tree=dist add --all --force .
commit="$(git commit-tree "$(git write-tree)" -m "Publish $(git rev-parse --short HEAD)")"
rm -f "$GIT_INDEX_FILE"
git push --force origin "$commit:refs/heads/gh-pages"
