#!/usr/bin/env bash
# Disposable GitHub-hosted runner. Never operate on a connected physical phone.
set -euo pipefail
: "${RUNNER_TEMP:?Run on a GitHub-hosted macOS runner}"
app="$RUNNER_TEMP/OneVoiceDerived/Build/Products/Debug-iphonesimulator/OneVoice.app"
test -d "$app"
udid=$(xcrun simctl list devices available -j | python3 -c '
import json, sys
devices=json.load(sys.stdin)["devices"]
for runtime, group in sorted(devices.items(),reverse=True):
    if ".iOS-" not in runtime: continue
    for device in group:
        if device["name"].startswith("iPhone") and device["state"]=="Shutdown":
            print(device["udid"])
            sys.exit(0)
sys.exit("No available iPhone simulator")')
echo "Using iPhone simulator $udid"
xcrun simctl boot "$udid"
trap 'xcrun simctl shutdown "$udid" || true' EXIT
xcrun simctl bootstatus "$udid" -b
xcrun simctl install "$udid" "$app"
bundle=app.onevoice.work
data=$(xcrun simctl get_app_container "$udid" "$bundle" data)
result="$data/tmp/onevoice-smoke.txt"
test ! -e "$result"
xcrun simctl launch "$udid" "$bundle" --onevoice-smoke
for attempt in {1..60}; do
    if [[ -s "$result" ]]; then
        cat "$result"
        echo
        grep -qx 'PASS' "$result"
        exit 0
    fi
    sleep 1
done
echo "No OneVoice simulator result in 60 seconds" >&2
exit 1
