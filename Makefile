CC      ?= gcc
CFLAGS  ?= -std=c99 -Wall -Wextra -O2
TARGET  := vm
OBJS    := build/main.o build/block.o build/algo.o

all: $(TARGET)

$(TARGET): $(OBJS)
	$(CC) $(CFLAGS) -o $@ $^

build/%.o: src/%.c src/vm.h | build
	$(CC) $(CFLAGS) -c -o $@ $<

build:
	mkdir -p build

run: $(TARGET)
	./$(TARGET)

clean:
	rm -rf build $(TARGET)

.PHONY: all run clean