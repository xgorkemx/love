#!/usr/bin/env bash
# Runs every PC client test and prints one table. A test fails when it exits
# non-zero, times out, or prints a SCRIPT ERROR (except the known start-up
# noise of a test script that names a class before the Game autoload exists).
# The local test account (hudtest) is backed up first and restored after
# every test, and settings.cfg is removed, so no player data is touched.
#   tools/pc/run_tests.sh [test_name ...]     (default: all)
set -u
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
PC="$ROOT/pc"
OUT="${TEST_OUT:-$(mktemp -d)}"
mkdir -p "$OUT"
GODOT="${GODOT:-godot}"
UD="${HOME}/.local/share/godot/app_userdata/Jade Caravan Online"
ACC="$UD/accounts/hudtest_dunhuang.json"
BAK="$OUT/hudtest_backup.json"
[ -f "$ACC" ] && cp "$ACC" "$BAK"
WINDOWED=(skill_test char_test ranger_test quest_test inv_test alchemy_test bowfx_test ai_test outskirts_test teleport_ui_test window_test)
HEADLESS=(net_test teleport_test testhero_test jewelry_test loot_test mobanim_test pets_test citygear_test preset_test peaks_test)
want=("$@")
[ ${#want[@]} -eq 0 ] && want=("${WINDOWED[@]}" "${HEADLESS[@]}")
# start-up noise: a -s script compiled before the Game autoload is registered
NOISE='Identifier not found: Game|Failed to compile depended scripts|Failed to load script "/'
restore() {
  [ -f "$BAK" ] && cp "$BAK" "$ACC"
  rm -f "$UD/settings.cfg"
}
fails=0
printf "%-14s %-6s %-22s %s\n" TEST RESULT CHECKS "SCRIPT ERRORS"
for t in "${want[@]}"; do
  log="$OUT/$t.log"
  if [[ " ${HEADLESS[*]} " == *" $t "* ]]; then
    (cd "$PC" && timeout 900 "$GODOT" --headless --path . -s "../tools/pc/tests/$t.gd") >"$log" 2>&1
  else
    (cd "$PC" && NOSHOTS=1 VK_ICD_FILENAMES="${VK_ICD_FILENAMES:-/usr/share/vulkan/icd.d/lvp_icd.json}" \
      timeout 900 xvfb-run -a -s "-screen 0 1600x900x24" "$GODOT" --path . --resolution 1600x900 \
      -s "../tools/pc/tests/$t.gd") >"$log" 2>&1
  fi
  code=$?
  restore
  errs=$(grep "SCRIPT ERROR" "$log" | grep -Ev "$NOISE" | wc -l)
  checks=$(grep -cE "^PASS" "$log")/$(grep -cE "^(PASS|FAIL)" "$log")
  res=ok
  { [ $code -ne 0 ] || [ "$errs" -gt 0 ]; } && { res=FAIL; fails=$((fails + 1)); }
  [ $code -eq 124 ] && res=TIMEOUT
  printf "%-14s %-6s %-22s %s\n" "$t" "$res" "$checks passed" "$errs"
  if [ "$res" != ok ]; then
    grep -E "^FAIL|SCRIPT ERROR" "$log" | grep -Ev "$NOISE" | head -5 | sed 's/^/    /'
  fi
done
[ -f "$BAK" ] && cmp -s "$BAK" "$ACC" && echo "test account restored"
echo "logs: $OUT"
exit $fails
