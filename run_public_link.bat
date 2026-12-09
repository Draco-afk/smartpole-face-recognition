@echo off
chcp 65001 >nul
title Smart Pole - public link
rem Opens a public https link to this laptop's Smart Pole so phones can use /m and get Push.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0deploy\tunnel\public_link.ps1"
pause
