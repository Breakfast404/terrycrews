#!/bin/bash
# Double-click this file to restart the Terry Crews bot after editing bot.py.
PLIST="$HOME/Library/LaunchAgents/com.bcasey.terrybot.plist"

echo "Restarting Terry bot..."
launchctl unload "$PLIST" 2>/dev/null
launchctl load "$PLIST"
sleep 3

if launchctl list | grep -q terrybot; then
    echo "✅ Bot restarted and running."
else
    echo "⚠️  Bot did not start. Check bot.log for errors."
fi

echo ""
echo "Press any key to close this window..."
read -n 1 -s
