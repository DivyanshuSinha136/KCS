@echo off
rem bootstrap.bat -- rebuild KCC on Windows with itself (no WSL, no other tools needed) and check the fixed point.
rem   bin\kcs.exe compiles src\main.kc -> build\kcc2.exe ; kcc2.exe compiles it again -> build\kcc3.exe ; they must be identical.
setlocal
if not exist build mkdir build
bin\kcs.exe src\main.kc -o build\kcc2.exe || (echo bootstrap FAILED at generation 1 & exit /b 1)
build\kcc2.exe src\main.kc -o build\kcc3.exe || (echo bootstrap FAILED at generation 2 & exit /b 1)
fc /b build\kcc2.exe build\kcc3.exe >nul
if errorlevel 1 (echo bootstrap FAILED: kcc2.exe and kcc3.exe differ & exit /b 1)
copy /y build\kcc3.exe bin\kcs.exe >nul
echo fixed point reached: kcc2.exe == kcc3.exe, installed bin\kcs.exe
