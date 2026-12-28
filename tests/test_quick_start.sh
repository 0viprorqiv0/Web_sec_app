#!/bin/sh
# Exercise start-web.sh in a disposable directory without Docker or network access.
set -eu
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$work/bin" "$work/sub"
cp start-web.sh "$work/"
cd "$work"
export PATH="$PWD/bin:$PATH"
export LOG="$PWD/calls"
cat >bin/python3 <<'EOF'
#!/bin/sh
if [ "$1" = -c ]; then exit 0; fi
if [ "$1" = -u ]; then shift; fi
echo "$*" >>"$LOG"
if [ "$1" = websecapp/check_lab.py ]; then exit "${CHECK_STATUS:-0}"; fi
exit "${WEB_STATUS:-0}"
EOF
chmod +x bin/python3

sh start-web.sh --help >urls
grep -q 'Usage:' urls
test ! -e calls
(cd sub && sh ../start-web.sh) >urls
grep -q 'Ready to sign in' urls
test "$(cat calls)" = "websecapp/lab.py compare
websecapp/check_lab.py --compare"
: >calls
sh start-web.sh compare >urls
test "$(cat calls)" = "websecapp/lab.py compare
websecapp/check_lab.py --compare"
: >calls
sh start-web.sh start >urls
test "$(cat calls)" = "websecapp/lab.py start
websecapp/check_lab.py"
for action in verify status stop prepare; do
    : >calls
    sh start-web.sh "$action"
    test "$(cat calls)" = "websecapp/lab.py $action"
done
: >calls
sh start-web.sh compare --help
test "$(cat calls)" = "websecapp/lab.py compare --help"
: >calls
sh start-web.sh check --compare
test "$(cat calls)" = "websecapp/check_lab.py --compare"
: >calls
if WEB_STATUS=7 sh start-web.sh; then exit 1; else test "$?" = 7; fi
test "$(cat calls)" = "websecapp/lab.py compare"
if CHECK_STATUS=9 sh start-web.sh start >urls 2>errors; then
    exit 1
else
    test "$?" = 9
fi
grep -q 'checks failed' errors
if grep -q 'Ready to sign in' urls; then exit 1; fi
echo "Quick-start checks passed."
