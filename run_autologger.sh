#!/bin/bash
cd /home/autologger/home-monitor
source .venv/bin/activate
python monitor_run.py > debug.txt
