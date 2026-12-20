## The **blackbox** program

[![Build Status](https://github.com/gear-tech/blackbox/workflows/CI/badge.svg)](https://github.com/gear-tech/blackbox/actions/workflows/ci.yml)

Program **blackbox** for [⚙️ Gear Protocol](https://github.com/gear-tech/gear) written in [⛵ Sails](https://github.com/gear-tech/sails) framework.

The program workspace includes the following packages:
- `blackbox` is the package allowing to build WASM binary for the program and IDL file for it.
  The package also includes integration tests for the program in the `tests` sub-folder
- `blackbox-app` is the package containing business logic for the program represented by the `Blackbox` structure.
- `blackbox-client` is the package containing the client for the program allowing to interact with it from another program, tests, or off-chain client.

### 🏗️ Building

```bash
cargo build --release
```

### ✅ Testing

```bash
cargo test --release
```

> [!TIP]
> For off-chain integration tests against a running node, add the `gsdk` feature:

```bash
cargo add sails-rs --dev --features gsdk
```

# License

The source code is licensed under the [MIT license](LICENSE).
