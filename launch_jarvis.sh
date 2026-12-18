#!/bin/bash
export DISPLAY=:0
systemctl --user start jarvis.service >/dev/null 2>&1
pkill -f jarvis_hud.py 2>/dev/null
nohup python3 /home/eesa/jarvis_hud.py >/tmp/jarvis_hud.log 2>&1 &
