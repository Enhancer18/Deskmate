# Builds the DESKMATE firmware for a desktop (screens, tests) and for the browser (WebAssembly).
# Needs: g++ (native) and clang + wasm-ld (web). On Ubuntu: sudo apt install clang lld
FW      := ../firmware/DESKMATE/DESKMATE.ino ../firmware/DESKMATE/dm_fonts.h
SHIM    := shim/dm_host.cpp shim/Arduino_GFX_Library.h shim/Wire.h shim/Preferences.h
EXPORTS := dm_init dm_tick dm_framebuffer dm_flush_count dm_backlight dm_touch \
           dm_serial_send dm_serial_buffer dm_serial_length dm_serial_clear __wasm_call_ctors malloc
WFLAGS  := --target=wasm32 -std=gnu++17 -O2 -w -nostdlib -nostdlibinc -ffreestanding \
           -fno-exceptions -fno-rtti -fno-threadsafe-statics -isystem web/libc/include -Ishim

all: native web

native: native/build/libdeskmate.so
native/build/libdeskmate.so: $(FW) $(SHIM)
	mkdir -p native/build
	g++ -std=gnu++17 -O2 -w -fPIC -shared -Ishim shim/dm_host.cpp -o $@

web: web/deskmate.wasm
web/deskmate.wasm: $(FW) $(SHIM) web/libc/libc.cpp
	mkdir -p web/build
	clang++ $(WFLAGS) -c shim/dm_host.cpp -o web/build/host.o
	clang++ $(WFLAGS) -c web/libc/libc.cpp -o web/build/libc.o
	wasm-ld --no-entry $(addprefix --export=,$(EXPORTS)) --allow-undefined \
	        -z stack-size=262144 --initial-memory=8388608 web/build/host.o web/build/libc.o -o $@

screens: native
	python3 native/render_screens.py

clean:
	rm -rf native/build web/build web/deskmate.wasm

.PHONY: all native web screens clean
