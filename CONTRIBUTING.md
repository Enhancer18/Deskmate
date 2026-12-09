# Contributing

Thanks for your interest in DeskMate! Issues and pull requests are welcome.

## Getting set up

```bash
git clone https://github.com/Enhancer18/Deskmate.git
cd Deskmate
pip install -r requirements-dev.txt
make -C simulator native      # g++ required
pytest
```

For the browser simulator you also need `clang` and `wasm-ld` (`sudo apt install clang lld`):

```bash
make -C simulator web
cp simulator/web/deskmate.wasm simulator/web/deskmate-sim.js site/simulator/
cd site && python -m http.server
```

## Guidelines

- **Firmware stays hardware-first.** Don't add code to `DESKMATE.ino` just for the simulator. Put host-only code in `simulator/shim/`.
- **Keep the protocol in sync.** If you add or change a serial message, update both programs and [docs/PROTOCOL.md](docs/PROTOCOL.md).
- **Privacy is a feature.** Camera changes must keep the rules in [docs/PRIVACY.md](docs/PRIVACY.md).
- **Tests.** Add a test for behaviour changes. Firmware behaviour can be tested through `simulator/native/deskmate_sim.py`.
- **Screenshots.** Regenerate with `make -C simulator screens` instead of editing images by hand.

## Reporting bugs

Use the issue templates. Include the firmware and companion versions, your OS and Python version, and the companion's console log.
