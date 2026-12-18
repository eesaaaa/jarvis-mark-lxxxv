#!/usr/bin/env bash
set -e

echo "=== Setting up J.A.R.V.I.S. // Mark LXXXV ==="
sudo apt update && sudo apt install -y python3-tk mpv
pip install -r requirements.txt

if [ ! -f "$HOME/.jarvis.env" ]; then
    read -r -p "Paste your Gemini API key: " KEY
    echo "GEMINI_API_KEY=\"$KEY\"" > "$HOME/.jarvis.env"
    chmod 600 "$HOME/.jarvis.env"
fi

chmod +x launch_jarvis.sh
echo "Done! Start J.A.R.V.I.S. with: ./launch_jarvis.sh"
