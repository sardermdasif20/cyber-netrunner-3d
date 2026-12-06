@echo off
echo Compiling 64-bit C++17 Netrunner Engine...
if exist "C:\msys64\ucrt64\bin\g++.exe" (
    "C:\msys64\ucrt64\bin\g++.exe" -O3 -std=c++17 -shared -static src/engine.cpp -o engine.dll
) else (
    g++ -O3 -std=c++17 -shared -static src/engine.cpp -o engine.dll
)
if %errorlevel% neq 0 (
    echo [ERROR] Compilation failed.
    pause
    exit /b %errorlevel%
)
echo Launching CYBERNET // 8-Bit Netrunner Deck...
python main.py
