#!/usr/bin/env bash
# Runs upload-files.sh against stub playwright-cli, gh and curl commands.
# usage: upload-files.test.sh   (exit 0 = all pass)
set -uo pipefail

SCRIPT="$(cd "$(dirname "$0")" && pwd -P)/upload-files.sh"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$WORK/bin" "$WORK/img"
printf 'png' > "$WORK/img/shot.png"

# playwright-cli stub: answers eval calls by what the JavaScript asks for.
cat > "$WORK/bin/playwright-cli" <<'EOF'
#!/usr/bin/env bash
for arg in "$@"; do last="$arg"; done
case "$*" in
  *" eval "*)
    echo "### Result"
    case "$last" in
      *user-login*) echo "\"${FAKE_LOGIN-}\"" ;;
      *file-attachment*) echo "false" ;;
      *upload/policies*)
        name="$(printf '%s' "$last" | sed -n "s/.*append('name', \"\([^\"]*\)\").*/\1/p")"
        ctype="$(printf '%s' "$last" | sed -n "s/.*append('content_type', '\([^']*\)').*/\1/p")"
        [ -n "${FAKE_TYPES_LOG-}" ] && echo "$name $ctype" >> "$FAKE_TYPES_LOG"
        policy='{"upload_url":"https://storage.example/upload","form":{"key":"k"},"asset_upload_url":"/upload/assets/1","asset_upload_authenticity_token":"t","asset":{"href":"https://github.com/user-attachments/assets/fake-'"$name"'"}}'
        jq -Rn --arg v "$policy" '$v' ;;
      *PUT*) echo "201" ;;
      *) echo "null" ;;
    esac ;;
esac
exit 0
EOF

cat > "$WORK/bin/gh" <<'EOF'
#!/usr/bin/env bash
echo 12345
EOF

cat > "$WORK/bin/curl" <<'EOF'
#!/usr/bin/env bash
echo 204
EOF
chmod +x "$WORK/bin/"*

failures=0
check() {
  local name="$1" expected_code="$2" expected_out="$3" login="$4"
  local out code
  out="$(PATH="$WORK/bin:$PATH" FAKE_LOGIN="$login" bash "$SCRIPT" owner/repo 7 "$WORK/img/shot.png" 2>/dev/null)"
  code=$?
  if [ "$code" = "$expected_code" ] && [ "$out" = "$expected_out" ]; then
    echo "pass: $name"
  else
    echo "FAIL: $name (exit $code, expected $expected_code; output '$out', expected '$expected_out')"
    failures=$((failures + 1))
  fi
}

check "logged-in session uploads even when the page has no file-attachment element" \
  0 "https://github.com/user-attachments/assets/fake-shot.png" "octocat"
check "session with no user-login meta exits 3" \
  3 "" ""

# --from-body: the script reads the image paths from the PR body itself and writes the URLs back,
# so the caller never builds a shell array (zsh-only array syntax trips Claude Code's safety check).
printf 'png' > "$WORK/img/after.png"
printf 'png' > "$WORK/img/after-dark.png"
cat > "$WORK/body.md" <<EOF
| | Before | After |
| **Screen** | <img src="$WORK/img/shot.png" width="400" /> | <img src="$WORK/img/after.png" width="400" /> |
![dark]($WORK/img/after-dark.png)
again <img src="$WORK/img/shot.png" />
EOF
asset="https://github.com/user-attachments/assets"
expected_body="| | Before | After |
| **Screen** | <img src=\"$asset/fake-shot.png\" width=\"400\" /> | <img src=\"$asset/fake-after.png\" width=\"400\" /> |
![dark]($asset/fake-after-dark.png)
again <img src=\"$asset/fake-shot.png\" />"

out="$(cd "$WORK" && PATH="$WORK/bin:$PATH" FAKE_LOGIN=octocat bash "$SCRIPT" owner/repo 7 --from-body body.md 2>/dev/null)"
code=$?
expected_out="$asset/fake-shot.png
$asset/fake-after.png
$asset/fake-after-dark.png"
if [ "$code" = 0 ] && [ "$out" = "$expected_out" ] && [ "$(cat "$WORK/body.md")" = "$expected_body" ]; then
  echo "pass: --from-body uploads each local image once, in body order, and rewrites the body with the URLs"
else
  echo "FAIL: --from-body (exit $code; output '$out'; body '$(cat "$WORK/body.md")')"
  failures=$((failures + 1))
fi

printf 'no images here\n' > "$WORK/empty.md"
out="$(PATH="$WORK/bin:$PATH" FAKE_LOGIN=octocat bash "$SCRIPT" owner/repo 7 --from-body "$WORK/empty.md" 2>&1)"
code=$?
if [ "$code" = 1 ] && [[ "$out" == *"No local file paths"* ]]; then
  echo "pass: --from-body with no local file paths exits 1"
else
  echo "FAIL: --from-body with no images (exit $code; output '$out')"
  failures=$((failures + 1))
fi

# Files other than images: each extension is sent with the content type GitHub expects for it.
# A wrong type makes GitHub reject the policy with "extension does not match the content type".
for f in demo.mp4 clip.mov clip.webm report.html spec.pdf notes.txt notes.md data.csv data.json run.log bundle.zip; do
  printf 'x' > "$WORK/img/$f"
done
types_log="$WORK/types.log"
: > "$types_log"
out="$(PATH="$WORK/bin:$PATH" FAKE_LOGIN=octocat FAKE_TYPES_LOG="$types_log" bash "$SCRIPT" owner/repo 7 \
  "$WORK/img/demo.mp4" "$WORK/img/clip.mov" "$WORK/img/clip.webm" "$WORK/img/report.html" "$WORK/img/spec.pdf" \
  "$WORK/img/notes.txt" "$WORK/img/notes.md" "$WORK/img/data.csv" "$WORK/img/data.json" "$WORK/img/run.log" \
  "$WORK/img/bundle.zip" 2>&1)"
code=$?
expected_types="demo.mp4 video/mp4
clip.mov video/quicktime
clip.webm video/webm
report.html text/html
spec.pdf application/pdf
notes.txt text/plain
notes.md text/markdown
data.csv text/csv
data.json application/json
run.log text/plain
bundle.zip application/zip"
if [ "$code" = 0 ] && [ "$(cat "$types_log")" = "$expected_types" ]; then
  echo "pass: videos and files are sent with their own content type"
else
  echo "FAIL: content types (exit $code; output '$out'; types '$(cat "$types_log")')"
  failures=$((failures + 1))
fi

printf 'x' > "$WORK/img/setup.exe"
out="$(PATH="$WORK/bin:$PATH" FAKE_LOGIN=octocat bash "$SCRIPT" owner/repo 7 "$WORK/img/setup.exe" 2>&1)"
code=$?
if [ "$code" = 1 ] && [[ "$out" == *"not an extension GitHub accepts"* ]]; then
  echo "pass: an extension GitHub does not accept exits 1 before any upload"
else
  echo "FAIL: unsupported extension (exit $code; output '$out')"
  failures=$((failures + 1))
fi

# Size limits: 10 MB for images, 100 MB for videos, 25 MB for every other file.
dd if=/dev/zero of="$WORK/img/big.png" bs=1 count=0 seek=$((10 * 1024 * 1024 + 1)) 2>/dev/null
dd if=/dev/zero of="$WORK/img/big.pdf" bs=1 count=0 seek=$((25 * 1024 * 1024 + 1)) 2>/dev/null
dd if=/dev/zero of="$WORK/img/big.mp4" bs=1 count=0 seek=$((100 * 1024 * 1024 + 1)) 2>/dev/null
for f in big.png big.pdf big.mp4; do
  out="$(PATH="$WORK/bin:$PATH" FAKE_LOGIN=octocat bash "$SCRIPT" owner/repo 7 "$WORK/img/$f" 2>&1)"
  code=$?
  if [ "$code" = 1 ] && [[ "$out" == *"over GitHub's"* ]]; then
    echo "pass: $f over its size limit exits 1"
  else
    echo "FAIL: $f size limit (exit $code; output '$out')"
    failures=$((failures + 1))
  fi
done

# A video over 10 MB uploads only to a repository on a paid plan: warn, do not refuse.
dd if=/dev/zero of="$WORK/img/mid.mp4" bs=1 count=0 seek=$((10 * 1024 * 1024 + 1)) 2>/dev/null
out="$(PATH="$WORK/bin:$PATH" FAKE_LOGIN=octocat bash "$SCRIPT" owner/repo 7 "$WORK/img/mid.mp4" 2>&1)"
code=$?
if [ "$code" = 0 ] && [[ "$out" == *"paid plan"* ]]; then
  echo "pass: a video between 10 and 100 MB uploads with a paid-plan warning"
else
  echo "FAIL: mid-size video (exit $code; output '$out')"
  failures=$((failures + 1))
fi

# --from-body finds videos on their own line and files in markdown links, not only images.
cat > "$WORK/files-body.md" <<EOF
### After

$WORK/img/demo.mp4

[report.html]($WORK/img/report.html)
EOF
out="$(PATH="$WORK/bin:$PATH" FAKE_LOGIN=octocat bash "$SCRIPT" owner/repo 7 --from-body "$WORK/files-body.md" 2>/dev/null)"
code=$?
expected_body="### After

$asset/fake-demo.mp4

[report.html]($asset/fake-report.html)"
if [ "$code" = 0 ] && [ "$(cat "$WORK/files-body.md")" = "$expected_body" ]; then
  echo "pass: --from-body uploads videos and files and rewrites their paths"
else
  echo "FAIL: --from-body with files (exit $code; output '$out'; body '$(cat "$WORK/files-body.md")')"
  failures=$((failures + 1))
fi

# --check-login prints the signed-in user (exit 0) or says how to log in (exit 3), so the caller
# never has to know where the profile lives.
out="$(PATH="$WORK/bin:$PATH" FAKE_LOGIN=octocat HOME="$WORK/home" bash "$SCRIPT" --check-login owner/repo 2>/dev/null)"
code=$?
if [ "$code" = 0 ] && [ "$out" = "octocat" ]; then
  echo "pass: --check-login prints the signed-in user"
else
  echo "FAIL: --check-login logged in (exit $code; output '$out')"
  failures=$((failures + 1))
fi
out="$(PATH="$WORK/bin:$PATH" FAKE_LOGIN= HOME="$WORK/home" bash "$SCRIPT" --check-login owner/repo 2>&1)"
code=$?
if [ "$code" = 3 ] && [[ "$out" == *"--headed https://github.com/login"* ]]; then
  echo "pass: --check-login without a login exits 3 with the login command"
else
  echo "FAIL: --check-login logged out (exit $code; output '$out')"
  failures=$((failures + 1))
fi

# A missing pinned profile is restored from playwright-cli's cache of an older session profile,
# where the login lived before the profile was pinned.
mkdir -p "$WORK/home2/Library/Caches/ms-playwright/daemon/abc123/ud-gh-attach-chrome"
printf 'cookie' > "$WORK/home2/Library/Caches/ms-playwright/daemon/abc123/ud-gh-attach-chrome/Cookies"
PATH="$WORK/bin:$PATH" FAKE_LOGIN=octocat HOME="$WORK/home2" bash "$SCRIPT" --check-login owner/repo >/dev/null 2>&1
if [ -f "$WORK/home2/.config/gh-attach/chrome-profile/Cookies" ]; then
  echo "pass: a missing pinned profile is copied from the playwright cache"
else
  echo "FAIL: pinned profile was not restored from the playwright cache"
  failures=$((failures + 1))
fi

# --from-body reads only the places the skill writes a path: <img src>, a markdown link or image,
# and a path alone on its line. A path in a sentence is prose and must never be uploaded.
printf 'secret' > "$WORK/img/debug.log"
printf 'x' > "$WORK/img/shot.mdx"
cat > "$WORK/prose-body.md" <<EOF
로그는 $WORK/img/debug.log 에 있음
<img src="$WORK/img/shot.png" width="200" />
설정은 ($WORK/img/shot.mdx) 참고
EOF
: > "$types_log"
out="$(PATH="$WORK/bin:$PATH" FAKE_LOGIN=octocat FAKE_TYPES_LOG="$types_log" bash "$SCRIPT" owner/repo 7 --from-body "$WORK/prose-body.md" 2>/dev/null)"
code=$?
if [ "$code" = 0 ] && [ "$(cat "$types_log")" = "shot.png image/png" ] && grep -q "로그는 $WORK/img/debug.log 에 있음" "$WORK/prose-body.md"; then
  echo "pass: --from-body ignores paths in prose and extensions that only start like a known one"
else
  echo "FAIL: --from-body prose paths (exit $code; uploaded '$(cat "$types_log")')"
  failures=$((failures + 1))
fi

[ "$failures" -eq 0 ]
