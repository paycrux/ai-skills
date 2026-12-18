#!/usr/bin/env bash
set -euo pipefail

usage="usage: upload-files.sh <owner/repo> <issue-or-pr-number> (<file> [file...] | --from-body <body.md>)
       upload-files.sh --check-login <owner/repo>"

# Every extension GitHub accepts as an attachment, the content type sent for it, and its size class.
# GitHub rejects a policy whose content type does not match the extension ("extension does not
# match the content type"), so an extension missing here fails instead of guessing a type.
# Source: https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/attaching-files
# Verified by a real upload: png, mp4, html. The other rows use the standard MIME type.
FILE_TYPES="
png image/png image
gif image/gif image
jpg image/jpeg image
jpeg image/jpeg image
svg image/svg+xml image
webp image/webp image
bmp image/bmp image
tif image/tiff image
tiff image/tiff image
mp4 video/mp4 video
mov video/quicktime video
webm video/webm video
mp3 audio/mpeg file
wav audio/wav file
pdf application/pdf file
doc application/msword file
docx application/vnd.openxmlformats-officedocument.wordprocessingml.document file
xls application/vnd.ms-excel file
xlsx application/vnd.openxmlformats-officedocument.spreadsheetml.sheet file
pptx application/vnd.openxmlformats-officedocument.presentationml.presentation file
rtf application/rtf file
txt text/plain file
md text/markdown file
log text/plain file
csv text/csv file
tsv text/tab-separated-values file
json application/json file
html text/html file
htm text/html file
xml text/xml file
yaml application/yaml file
yml application/yaml file
patch text/x-diff file
zip application/zip file
gz application/gzip file
tgz application/gzip file
"
MB=$((1024 * 1024))
IMAGE_LIMIT=$((10 * MB))
VIDEO_FREE_LIMIT=$((10 * MB))
VIDEO_LIMIT=$((100 * MB))
FILE_LIMIT=$((25 * MB))

# Prints "<content-type> <class>" for a file name, or nothing when GitHub does not accept it.
file_type() {
  local ext
  ext="$(printf '%s' "${1##*.}" | tr '[:upper:]' '[:lower:]')"
  printf '%s\n' "$FILE_TYPES" | awk -v e="$ext" '$1 == e { print $2, $3; exit }'
}

SESSION="${GH_UPLOAD_SESSION:-gh-attach}"
# playwright-cli keys its default profile on a daemon hash that changes across installs, which silently drops the GitHub login
PROFILE="${GH_UPLOAD_PROFILE:-$HOME/.config/gh-attach/chrome-profile}"
PW=(playwright-cli --session "$SESSION")

for cmd in playwright-cli jq curl gh; do
  command -v "$cmd" >/dev/null 2>&1 || { echo "$cmd is required" >&2; exit 1; }
done

pw_result() {
  "${PW[@]}" eval "$1" 2>/dev/null | sed -n '/^### Result$/{n;p;q;}'
}

# Opens the session on a GitHub page and sets $login, or exits 3 with the login command.
open_session() {
  # Before the profile was pinned, playwright-cli kept the session's profile under its daemon
  # cache. Restore the newest such copy so an existing login is not lost.
  if [ ! -d "$PROFILE" ]; then
    local cached
    cached="$(ls -dt "$HOME"/Library/Caches/ms-playwright/daemon/*/"ud-$SESSION-chrome" 2>/dev/null | head -n 1 || true)"
    if [ -n "$cached" ]; then
      mkdir -p "$(dirname "$PROFILE")"
      cp -R "$cached" "$PROFILE"
      echo "Restored the $SESSION profile from $cached" >&2
    fi
  fi

  "${PW[@]}" open --persistent --profile "$PROFILE" "$1" >/dev/null 2>&1
  sleep 3

  # The login check reads the signed-in user, not the upload form: the new React PR page has no
  # file-attachment element even when the session is logged in.
  login="$(pw_result "() => document.querySelector('meta[name=user-login]')?.content || ''" | jq -r '.')"
  if [ -z "$login" ] || [ "$login" = "null" ]; then
    echo "Browser session '$SESSION' is not logged in to GitHub (no user-login meta on the page)." >&2
    echo "Log in once: playwright-cli --session $SESSION open --persistent --profile $PROFILE --headed https://github.com/login" >&2
    "${PW[@]}" close >/dev/null 2>&1 || true
    exit 3
  fi
}

if [ "${1-}" = "--check-login" ]; then
  REPO="${2:?$usage}"
  open_session "https://github.com/$REPO"
  "${PW[@]}" close >/dev/null 2>&1 || true
  echo "$login"
  exit 0
fi

REPO="${1:?$usage}"
ISSUE="${2:?$usage}"
shift 2
[ "$#" -gt 0 ] || { echo "$usage" >&2; exit 1; }

# --from-body exists so the caller never builds a shell array: zsh-only array syntax makes
# Claude Code's command parser ask for approval even in bypassPermissions mode.
body_file=""
if [ "$1" = "--from-body" ]; then
  [ -f "${2-}" ] || { echo "Body file not found: ${2-}" >&2; exit 1; }
  body_file="$(cd "$(dirname "$2")" && pwd -P)/$(basename "$2")"
  set --
  # Read only the three places the skill writes a local path: <img src="...">, a markdown link or
  # image ](...), and a path alone on its line. A path inside a sentence is prose, never an upload.
  while IFS= read -r path; do
    [ -n "$(file_type "$path")" ] && set -- "$@" "$path"
  done < <(perl -ne '
    while (/<img\b[^>]*\bsrc="(\/[^"]+)"/g) { print "$1\n" }
    while (/\]\((\/[^)\s]+)\)/g) { print "$1\n" }
    print "$1\n" if /^\s*(\/\S+)\s*$/;
  ' "$body_file" | awk '!seen[$0]++')
  [ "$#" -gt 0 ] || { echo "No local file paths in $body_file" >&2; exit 1; }
fi
sources=("$@")
urls=()

# Check every file before the browser opens, so a bad file never leaves half the body uploaded.
images=()
for img in "$@"; do
  [ -f "$img" ] || { echo "File not found: $img" >&2; exit 1; }
  read -r _ class <<<"$(file_type "$img")"
  if [ -z "$class" ]; then
    echo "$(basename "$img") is not an extension GitHub accepts as an attachment" >&2
    exit 1
  fi
  size="$(wc -c < "$img" | tr -d ' ')"
  case "$class" in
    image) limit=$IMAGE_LIMIT ;;
    video) limit=$VIDEO_LIMIT ;;
    *) limit=$FILE_LIMIT ;;
  esac
  if [ "$size" -gt "$limit" ]; then
    echo "$img is $((size / MB)) MB, over GitHub's $((limit / MB)) MB limit for this file type" >&2
    exit 1
  fi
  if [ "$class" = video ] && [ "$size" -gt "$VIDEO_FREE_LIMIT" ]; then
    echo "warning: $img is over 10 MB; GitHub accepts it only in a repository on a paid plan" >&2
  fi
  images+=("$(cd "$(dirname "$img")" && pwd -P)/$(basename "$img")")
done


open_session "https://github.com/$REPO/issues/$ISSUE"
# Close the browser on every exit, so a failed upload never leaves the profile locked for the retry.
trap '"${PW[@]}" close >/dev/null 2>&1 || true' EXIT

REPO_ID="$(gh api "repos/$REPO" --jq .id)"

for img in "${images[@]}"; do
  name="$(basename "$img")"
  size="$(wc -c < "$img" | tr -d ' ')"
  read -r type _ <<<"$(file_type "$img")"

  # Ask GitHub for an upload policy directly, the same request its own uploader sends.
  policy_js="async () => {
    const nonce = document.querySelector('meta[name=fetch-nonce]')?.content || '';
    const body = new FormData();
    body.append('name', $(jq -Rn --arg v "$name" '$v'));
    body.append('size', '$size');
    body.append('content_type', '$type');
    body.append('repository_id', '$REPO_ID');
    const res = await fetch('/upload/policies/assets', {
      method: 'POST',
      body,
      headers: {
        Accept: 'application/json',
        'X-Requested-With': 'XMLHttpRequest',
        'GitHub-Verified-Fetch': 'true',
        'X-Fetch-Nonce': nonce
      }
    });
    return await res.text();
  }"

  policy="$(pw_result "$policy_js" | jq -r '.')"
  upload_url="$(echo "$policy" | jq -r '.upload_url // empty' 2>/dev/null || true)"
  if [ -z "$upload_url" ]; then
    echo "Failed to get upload policy for: $img (logged in as $login)" >&2
    echo "$policy" | head -c 300 >&2
    "${PW[@]}" close >/dev/null 2>&1 || true
    exit 1
  fi

  curl_args=(-s -o /dev/null -w '%{http_code}' -X POST "$upload_url")
  while IFS= read -r field; do
    curl_args+=(-F "$field")
  done < <(echo "$policy" | jq -r '.form | to_entries[] | "\(.key)=\(.value)"')
  curl_args+=(-F "file=@$img;type=$type")

  status="$(curl "${curl_args[@]}")"
  case "$status" in
    2*) ;;
    *) echo "Storage upload failed ($status) for: $img" >&2; exit 1 ;;
  esac

  finalize_url="$(echo "$policy" | jq -r '.asset_upload_url')"
  finalize_token="$(echo "$policy" | jq -r '.asset_upload_authenticity_token')"
  finalize_js="async () => {
    const body = new FormData();
    body.append('authenticity_token', $(jq -Rn --arg v "$finalize_token" '$v'));
    const res = await fetch($(jq -Rn --arg v "$finalize_url" '$v'), {
      method: 'PUT',
      body,
      headers: { Accept: 'application/json', 'X-Requested-With': 'XMLHttpRequest' }
    });
    return res.status;
  }"
  final_status="$(pw_result "$finalize_js")"
  case "$final_status" in
    2*) ;;
    *) echo "Asset finalize failed ($final_status) for: $img" >&2; exit 1 ;;
  esac

  url="$(echo "$policy" | jq -r '.asset.href')"
  echo "$url"
  urls+=("$url")
done

"${PW[@]}" close >/dev/null 2>&1 || true

if [ -n "$body_file" ]; then
  # The trailing x keeps the body's final newlines through command substitution.
  body="$(cat "$body_file"; printf x)"
  body="${body%x}"
  for i in "${!sources[@]}"; do
    body="${body//"${sources[$i]}"/${urls[$i]}}"
  done
  printf '%s' "$body" > "$body_file"
fi
