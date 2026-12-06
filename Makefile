CXX = g++
CXXFLAGS = -O3 -std=c++17 -Wall

ifeq ($(OS),Windows_NT)
	TARGET = engine.dll
	LDFLAGS = -shared -static
else
	TARGET = libengine.so
	LDFLAGS = -shared -fPIC
endif

all: $(TARGET)

$(TARGET): src/engine.cpp include/engine.h
	$(CXX) $(CXXFLAGS) $(LDFLAGS) -o $(TARGET) src/engine.cpp

run: all
	python main.py

clean:
	rm -f engine.dll libengine.so netrunner_hi.bin
