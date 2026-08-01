@echo off
cd /d "D:\distr\Github projects\PreTripInspection\fleet"
call venv\Scripts\activate
python wsgi.py
pause