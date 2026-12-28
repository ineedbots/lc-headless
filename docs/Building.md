# Building

[Back to README](../README.md) · [Features](Features.md) · [Requirements](Requirements.md) · [Configuration](Configuration.md) · [Running](Running.md)

Build commands below run from the repository root. The project uses C++20, CMake presets and vcpkg manifest dependencies. You do not need a running game server to build or run the ordinary tests.

## Windows toolchain

Install Visual Studio 2022 with the **Desktop development with C++** workload, including MSVC and CMake 3.25 or newer. The Windows presets select the `Visual Studio 17 2022` generator. Ensure `git`, `cmake`, `ctest` and `cpack` are available in the shell; a Visual Studio developer PowerShell supplies its installed build tools.

You can use an existing vcpkg checkout, including Visual Studio's, by setting `VCPKG_ROOT` to it. To create a separate checkout in PowerShell:

```powershell
git clone https://github.com/microsoft/vcpkg "$env:USERPROFILE/vcpkg"
& "$env:USERPROFILE/vcpkg/bootstrap-vcpkg.bat"
$env:VCPKG_ROOT = "$env:USERPROFILE/vcpkg"
```

This sets the variable for the current shell. If using a persistent user environment variable, open a new terminal afterward. The x86 preset requires the x86 MSVC tools and uses a separate build directory and dependency triplet.

## Linux toolchain

Install Clang, CMake 3.25 or newer and Ninja. The standard library must support C++20 `<format>`: libstdc++ 13 or newer, or libc++ 17 or newer. The supplied Linux preset selects `clang++` and uses its default standard library. Builds are tested on Ubuntu 24.04 and Arch, on x64 and arm64.

Ubuntu 24.04:

```sh
sudo apt install build-essential clang cmake ninja-build git curl zip unzip tar pkg-config perl
```

Arch:

```sh
sudo pacman -S --needed base-devel clang cmake ninja git curl zip unzip tar perl
```

Set up vcpkg if it is not already available:

```sh
git clone https://github.com/microsoft/vcpkg "$HOME/vcpkg"
"$HOME/vcpkg/bootstrap-vcpkg.sh"
export VCPKG_ROOT="$HOME/vcpkg"
```

Add the export to your shell startup file to retain it for future terminals. Do not shallow-clone vcpkg: [vcpkg.json](../vcpkg.json) pins a historical baseline and requires the corresponding Git history.

Ubuntu 22.04's default libstdc++ is too old for `<format>`. Installing a newer Clang alone does not replace that standard library. Use a toolchain with a supported library or a newer distribution.

## Dependencies

CMake reads the vcpkg toolchain from `$VCPKG_ROOT/scripts/buildsystems/vcpkg.cmake` (`$env:VCPKG_ROOT` in PowerShell). Configure installs these dependencies automatically:

| Dependency | Use |
|---|---|
| Boost.Asio and Boost.Beast | TCP, WebSocket and asynchronous networking. |
| OpenSSL | TLS for `wss`. |
| bzip2 and zlib | Compressed game-cache archives and maps. |
| SQLiteCpp and SQLite | SQLite-backed fleet history and query storage. |
| nlohmann/json | Configuration and JSON data. |
| pocketpy | Embedded Python interpreter. |
| Catch2 | Native test runner. |

The library exports nlohmann/json and `JSON_DIAGNOSTICS=1` to its consumers because
public headers expose JSON types. Applications and tests must use the same setting
to keep those types and their ABI consistent.

[vcpkg-configuration.json](../vcpkg-configuration.json) enables the [pocketpy overlay port](../ports/pocketpy), which supplies version 2.2.0 rather than the registry's older 1.x versions. Keep the overlay and manifest with the source tree. CPython is not needed for the normal build: CMake embeds the project's Python standard library using [EmbedStdlib.cmake](../cmake/EmbedStdlib.cmake).

CI primes the pinned Boost license in vcpkg's download cache from the official
Boost mirror, verifying the SHA512 recorded in the pinned registry before writing
it. This avoids intermittent HTTP 503 responses from the raw GitHub endpoint.
If the mirror is unavailable, normal vcpkg downloads still run; verification is
never disabled and dependency versions are unchanged.

## Configure, build and test

The first configure can take a while because it builds dependencies. Run one platform's sequence:

| Target | Configure | Build Release | Test Release | Output directory |
|---|---|---|---|---|
| Windows x64 | `cmake --preset windows-msvc` | `cmake --build --preset windows-release --parallel` | `ctest --preset windows-release` | `build/windows-msvc/Release/` |
| Windows x86 | `cmake --preset windows-msvc-x86` | `cmake --build --preset windows-x86-release --parallel` | `ctest --preset windows-x86-release` | `build/windows-msvc-x86/Release/` |
| Linux x64 or arm64 | `cmake --preset linux-clang` | `cmake --build --preset linux-release --parallel` | `ctest --preset linux-release` | `build/linux-clang/Release/` |

The Linux build is native to the host architecture; these presets do not cross-compile. Windows selects `x64-windows-static-md` or `x86-windows-static-md` for vcpkg.

For Debug, keep the configure preset and replace `release` with `debug` in the build and test presets. The output moves to `Debug/`. The generators support multiple configurations in the same build directory; there is no need to set `CMAKE_BUILD_TYPE`. Release builds treat compiler warnings as errors.

Each build produces `Rs2004Headless` and `Rs2004HeadlessTests` (with `.exe` on Windows). Everything under `src/` except `main.cpp` builds into `Rs2004HeadlessLib`, which both executables link. Windows also produces `Rs2004Headless.sln` in the build directory for Visual Studio.

To run a source-built client, keep the repository root as the working directory and invoke the executable by its output path. See the [running guide](Running.md#first-login).

## Selecting embedded Python specs

See [the isolation design and validation record](design/StdlibSpecIsolation.md)
for the inventory and timing tradeoffs.

Each ordinary `test_*.py` directly under `tests/Stdlib/`, `tests/Stdlib/rs2b0t/`,
`rs2b0t/quests/` and `rs2b0t/slow/` has one primary Catch2 case named
`Python spec: <path relative to tests/Stdlib>`. Each case owns a fresh VM;
plain `test_*` functions still share their file's fixture, and ordinary ported files
retain a whole-file `run_specs` watchdog. The two large AccountLeveler integration
and members-combat files instead have explicit cases per registered scenario,
including each `test_each` row. Their cases append `: <scenario>` to the filename;
select all of a file's cases with a trailing `*` in Catch2. These measured
watchdog failures retain every original scenario and matrix iteration, with
a fresh fixture and unchanged watchdog per scenario. `[SpecInventory]` compares
the loaded module's registered names with the explicit scenario table, rejecting
missing, extra or duplicate entries when those files change. CTest can schedule files independently
and reports the file in failures and timing output.

Plain specs use a one-second watchdog per call, except
`test_quest_engine_edge_workflows.py`, which uses ten seconds because its first
fixture imports the full quest registry in Windows Debug builds. Production
script watchdog settings are unchanged.

```powershell
ctest --preset windows-debug -R 'Python spec: rs2b0t/test_upstream_p9_catalogs' --output-on-failure
& build/windows-msvc/Debug/Rs2004HeadlessTests 'Python spec: rs2b0t/test_upstream_p9_catalogs.py'
```

Use the corresponding Linux preset/binary on Linux. `[PlainSpec]` and
`[PortedSpec]~[Slow]` select their default Catch2 groups; `[Stdlib]` retains the default stdlib
selection. Replace the former aggregate case plus `-c test_name.py` with the
file's named case. Ported cases also retain the filename section for existing
`-c` filters when selecting a new case.

CMake's `CONFIGURE_DEPENDS` detects added/removed files during a normal build;
no registration list needs editing. Cache-backed `rs2b0t/nav/test_*.py` files
are likewise discovered as `Walker data: <filename>` and skip without the 289
cache. The existing AccountLeveler cache matrix retains its 14 bounded cases,
which partition that file's selected specs. New matrix scenarios must be added
to those explicit groups. `[SpecInventory]` compares source files against the
compiled registrations and checks hidden scopes. The additional market wire
integration case deliberately reuses its Python fixture to test native encoding.

Full-size `rs2b0t/slow/` files remain hidden and excluded from default CTest and
coverage collection. Run them explicitly with `Rs2004HeadlessTests '[Slow]'`;
each has its own file case and retains the one-hour VM limit. Ordinary ported
files retain 60-second VM limits; plain calls retain one second. CTest limits
remain 300 seconds normally and 900 seconds with tracing. Splitting cases does
not increase these limits.

Account policy tests can provide `AccountOptions_s::now`, a per-instance callback
returning monotonic `steady_clock::time_point` values. It defaults to
`steady_clock::now`. Account lifecycle, script stepping and reporting use this
same time domain, including loop-wait calculations. Tests advance time across
idle, summary, relog and kill-grace boundaries while pumping real loopback I/O;
`GameClient` retry, keepalive, silence and logout timers keep their real clock.
Existing reporter/policy explicit-now APIs remain available for unit tests.

## Test data

The Catch2 suite uses fake game servers on loopback ports and does not require a live server. It also loads the example Python scripts, so changes that break an example are detected.

Tests needing real cache data skip when their environment variable is absent. Set any caches you have before running CTest:

| Environment variable | Cache directory |
|---|---|
| `RS2004_CACHE_DIR` | Revision 289, typically `<289 server>/engine/data/pack`. |
| `RS2004_CACHE_DIR_291` | Revision 291, typically `<291 server>/engine/data/pack`. |
| `RS2004_CACHE_DIR_274` | Revision 274, typically `<274 server>/engine/data/pack`. |
| `RS2004_CACHE_DIR_225` | Revision 225, typically `<225 server>/engine/data/pack/client`. |

For example, in PowerShell use `$env:RS2004_CACHE_DIR = 'C:/servers/289/engine/data/pack'`; in a POSIX shell use `export RS2004_CACHE_DIR=/path/to/289/engine/data/pack`. Test caches are controlled by these variables, independently of `client.jsonc`.

## Source quality checks

CI uses Python 3.12 and clang-format **19.1.5**. Install that exact formatter in a
virtual environment (activate it before running the checks):

```sh
python -m pip install -r tools/quality/requirements.txt
python -B -m unittest discover -s tools/quality
python -B -m unittest discover -s tools/fleet
python -B -m unittest discover -s tools/accounts
python -I tools/quality/format.py
python -I tools/port/lint.py src/Script/Stdlib scripts tests/Stdlib
python -B -m unittest discover -s tools/port
```

These commands are identical locally and in CI (`python3` can replace `python`
on Linux). `format.py --clang-format <path>` selects a particular executable;
the wrapper rejects versions other than 19.1.5. It checks every `.cpp` and `.hpp`
under `src/` and `tests/`, with no legacy baseline or changed-file exemption.
Dependencies, `ports/`, `thirdparty/`, and generated output under `build/` are
outside that scope. CI checks without modifying files; locally,
`python -I tools/quality/format.py --fix` applies the same configuration.

`InsertBraces: true` makes ordinary unbraced control statements fail the format
check, including the formerly unbraced lifecycle test loop. The probes check
both rejection diagnostics and accepted corrected code. clang-format does not
perform full semantic analysis and skips brace insertion in macros and when
braces would enclose preprocessor directives. Review those cases and the other
conventions (ownership, names, include correctness, blank-line grouping, etc.)
separately. See [LLVM's InsertBraces documentation](https://releases.llvm.org/19.1.0/tools/clang/docs/ClangFormatStyleOptions.html#insertbraces).

Dialect checking includes all application modules, runnable scripts, and
pocketpy-executed Python specs/helpers under `tests/Stdlib/`. CPython-only tools
under `tools/` and editor-only `.pyi` stubs are excluded. The linter's existing
undefined-name rule deliberately skips runtime specs, whose fixtures inject
names; its wildcard-import exemption also remains. Other dialect rules still
apply to these files. Embedded Python string literals in C++ tests are exercised
by native tests rather than scanned as Python files. A finding prints
`file:line: message` and exits nonzero. Porting-tool self-tests remain in CI.

## Coverage

Coverage uses dedicated presets and additional tools; normal build presets do not enable instrumentation. For account scripts' line timings, see [Script profiling](Running.md#script-profiling).

### Native code coverage

Native coverage uses a separate Linux Clang Debug build. Install Python 3 and LLVM's coverage tools
(`sudo apt install python3 llvm libclang-rt-dev` on Ubuntu 24.04), with `llvm-cov` and `llvm-profdata` matching the compiler's
major version. Keep `VCPKG_ROOT` set as for a normal build, then run from the repository root:

```sh
python3 tools/coverage/native.py
```

To include real-cache tests with revision 289 in `data/cache` and the older revisions in its `225` and
`274` subdirectories, set their paths before collecting coverage:

```sh
export RS2004_CACHE_DIR="$PWD/data/cache"
export RS2004_CACHE_DIR_225="$PWD/data/cache/225"
export RS2004_CACHE_DIR_274="$PWD/data/cache/274"
python3 tools/coverage/native.py
```

The command configures and builds the `linux-coverage` preset, runs CTest with four parallel workers, and writes
`build/linux-coverage/coverage/html/index.html`, `coverage.lcov`, `summary.txt`, and `summary.json`. Use
`--parallel N` to change build and test parallelism, or `--no-build` to collect from an existing coverage build.
Each run clears its previous reports and profiles. Test failures still fail the command; any reports produced
from a failed run are partial. LLVM coverage warnings also fail collection, including mapping warnings
that LLVM reports with exit status zero. After coverage build changes, rebuild before using `--no-build`.

The report includes authored C++ under `src/`, including headers and code not referenced by the tests.
Tests, dependencies, and generated embedded Python are excluded. Application tests launch the built client
in temporary working directories with synthetic caches and a loopback server. These child processes inherit
the coverage environment, so startup, shutdown and `main.cpp` contribute to the report too. The test target
builds the client executable as a dependency. Collection uses the whole-archive test binary plus the small
`main.cpp` object to avoid conflicting duplicate constexpr mappings from the full client binary.
Credential and proxy serializers use authored function bodies so their executed mappings remain in
the source report; see [the serializer coverage investigation](design/ConfigDesign.md#9-authored-credential-and-proxy-serializers-167).
Linux terminal tests use private pseudo-terminals to check raw
input and terminal restoration. C++ exercised by the embedded script tests contributes to native coverage.
Python source coverage has its own report below.

CI uploads the same report as the `native-coverage-linux-x64` artifact and publishes a summary. Coverage
percentages are informational; test or collection failures fail the job. Real-cache tests skip without their
cache environment variables, and hidden `[Slow]` tests are excluded from this baseline. Reports from runs with
cache data can therefore differ from CI. Normal build and test presets do not enable instrumentation.

### Stdlib script coverage

Run with CPython on Linux or Windows (with the normal CMake/vcpkg build environment available):

```sh
python3 tools/coverage/script.py       # Windows: python tools/coverage/script.py
```

This uses the separate `linux-script-coverage` or `windows-script-coverage` Debug preset, builds the tests, and
collects line trace events from the application's pocketpy VM while running the full CTest suite. LLVM tools
are not required. Reports are written under `build/<preset>/script-coverage/`: `html/index.html`,
`coverage.lcov`, `summary.txt`, and `summary.json`. Use `--parallel N` to change build/test parallelism or
`--no-build` to reuse that build. Each collection clears its previous script profiles and reports.

The denominator comes from compiling every embedded stdlib file and walking its bytecode and nested
function declarations without executing them. Unimported modules and uncalled function bodies therefore
remain uncovered. Compiler-generated implicit returns are excluded, matching pocketpy's trace events.
The runner checks embedded sources against the checkout and fails if a rebuild is needed. Only
`src/Script/Stdlib/**/*.py` contributes; script tests, example/account scripts and pocketpy's own modules are
excluded. Counts represent line trace events, which pocketpy can coalesce, rather than exact statement counts.
Script branch coverage is not collected.

Tracing is test-only and opt-in through the runner. Normal application builds do not include the collector.
Coverage presets retain 900 seconds per test instead of 300 to accommodate tracing overhead.
Each Python spec file is independently scheduled; there is no aggregate ported case. Script fixtures retain five times their normal VM
watchdog duration while collecting coverage; VM deadline tests retain their original limits. Cache-dependent tests
still skip without cache data, and hidden `[Slow]` tests are excluded. Test or collection errors fail the command;
reports from failed test runs are marked partial. The command also fails if any stdlib file has less than
95% line coverage, comparing unrounded counts. Empty modules count as 100%.

CI reuses the native coverage build with `python3 tools/coverage/script.py --preset linux-coverage --no-build`
and uploads a separate `stdlib-coverage-linux-x64` artifact. Native and script percentages stay separate.

## Address and undefined-behavior sanitizers

Use the separate Linux Clang Debug preset. On Ubuntu 24.04, install
`clang-18 libclang-rt-18-dev llvm-18` in addition to the normal build tools, and
keep `VCPKG_ROOT` set. CI uses this Clang 18 toolchain and the same commands:

```sh
cmake --preset linux-sanitizers -DCMAKE_CXX_COMPILER=clang++-18
cmake --build --preset linux-sanitizers --parallel
ASAN_SYMBOLIZER_PATH=/usr/bin/llvm-symbolizer-18 ctest --preset linux-sanitizers --parallel 4 --output-junit sanitizer-results.xml
```

Other supported Linux Clang versions can use `cmake --preset linux-sanitizers`
with their matching sanitizer runtime and `llvm-symbolizer` on `PATH`.
The preset enables `ASAN_OPTIONS=detect_leaks=1:halt_on_error=1:symbolize=1:exitcode=86` and
`UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1:exitcode=87`. Distinct failure
codes prevent child-process diagnostics being mistaken for an expected ordinary
application failure. Compilation also disables
sanitizer recovery, retains debug symbols/frame pointers, and disables sibling
call optimization. Both executables link the sanitizer runtime; project library,
entrypoint, generated stdlib source and test code are instrumented consistently.
Diagnostics fail the tests; no suppressions are configured. See the upstream
[ASan](https://clang.llvm.org/docs/AddressSanitizer.html) and
[UBSan](https://clang.llvm.org/docs/UndefinedBehaviorSanitizer.html) documentation.

Catch2 tags are exposed as CTest labels. The test preset explicitly selects
packet/ISAAC/receive-buffer tests, cache readers and decoders (including optional
real-cache tests), entity/zone/server packet decoders, login/game clients,
TCP/WebSocket/TLS/SOCKS5/HTTP transport, account lifecycle/runner and application
startup/shutdown tests. The exact label list is in `CMakePresets.json`; inspect
the selection with `ctest --preset linux-sanitizers --show-only`. Fake-server
tests need no live server. Real-cache tests still skip without their cache
variables. Tests outside the selected labels are left to the normal suite.

CTest writes diagnostics to `build/linux-sanitizers/Testing/Temporary/` and the
JUnit file to `build/linux-sanitizers/sanitizer-results.xml`; CI uploads both even
on failure. Child application processes inherit the sanitizer environment.
Third-party headers/templates compiled into project code are instrumented, but
vcpkg/system libraries (including pocketpy, compression and TLS implementations)
are not rebuilt with sanitizer flags. This does not provide full dependency
instrumentation or replace normal platform/Release checks. The job reuses the
Linux dependency binary cache. Coverage and sanitizer instrumentation are kept
in separate build directories; enabling both is rejected at configure time.

## Package a release archive

Build and test Release first, then run the matching CPack preset:

```powershell
cpack --preset windows-release
# For x86: cpack --preset windows-x86-release
```

```sh
cpack --preset linux-release
```

Archives go to `build/packages/`: ZIP on Windows and TGZ on Linux. Packaging includes the client, project license, README, sample configs, example scripts, type stubs, navigation data and third-party licenses. It omits the test executable, private account files and server cache. The [install rules](../CMakeLists.txt) define the archive's contents.

The [release workflow](../.github/workflows/release.yml) builds and tests Windows x64/x86 and Linux x64/arm64 before packaging. A version tag must match the version in `CMakeLists.txt`; an optional prerelease suffix marks a prerelease. Running CPack locally creates an archive without publishing it.

## Project layout

```
src/
├── main.cpp
├── Application/              startup, the command line, Ctrl+C
│   └── Requests/             request admission, safe-point dispatch, Operations/ and Type/
├── Accounts/                 each account's lifecycle, the main loop over all accounts and console commands
│   └── Reporting/            fleet samplers, progress reports, file output, idle summaries and Type/ for reporting values and fleet payloads
├── Config/                   client.jsonc and the account files: the structs, parsing, rules, the JSONC editor
├── Console/                  the logger, log files and console output, console input and its commands
├── Database/                 FleetDatabaseSchema for setup; FleetRecordStore for SQL/retention; FleetDatabase for queuing; Type/ for stream IDs and the record variant
├── Http/                     operator HTTP listener, routing and endpoints, including WebSocket upgrades
├── Websockets/
│   ├── (root)                operator WebSocket session and buffered upgrade stream
│   └── Events/               publishing, subscriptions, protocol, Definitions/ and Type/
├── Script/
│   ├── (root)                pocketpy runtime and interpreters, what the bindings reach, messages between scripts
│   ├── Bindings/             the _core functions, one class per area
│   ├── Convert/              Python values to and from C++
│   └── Host/                 one account's script: its schedule, hooks and events
├── Cache/                    reading the server's cache: the store, archives, definitions, map squares, login CRCs, the logout button
├── Game/
│   ├── GameClient            login, reconnects, logout, polling the connection
│   ├── Map/                  each account's collision map and scenery, and the route search
│   ├── Nav/                  the world graph and the long-distance walker's data
│   ├── Query/                searches over the game state: entities, inventories, the player, reachability
│   ├── Menu/, Interface/     menu ops, interfaces and dialogue
│   ├── Net/                  login handshake, reading and writing packets
│   ├── Protocol/             opcodes, client packet builders, text encodings
│   ├── Decode/               turns server packets (including player, NPC and zone updates) into game state
│   └── State/                the game state, and the event log that script hooks receive
├── Io/                       network transport, packet buffer, ISAAC cipher
└── Utils/                    shared helpers: strings, files, big integers for RSA, file watcher
tests/                        Catch2 tests in the same folders as src/; Support/ holds the fake game server and other helpers
scripts/                      bot scripts: bots/, examples/, and typings/ for editors
accounts/                     account files (ignored by git) and the sample file
ports/pocketpy/               vcpkg overlay port for pocketpy 2.2.0
docs/                         user guides, scripting reference, and design/ for designs and protocol references
tools/                        data exporters for rs2b0t's walker and catalogs, and fleet/ for the local fleet view
thirdparty/                   licenses of the projects code was ported from
```

Everything in `src/` except `main.cpp` builds into a static library. The client and the tests both link that library, so the tests run the same code that ships.

## Build troubleshooting

| Failure | Check |
|---|---|
| vcpkg toolchain file not found | Set `VCPKG_ROOT` to the checkout containing `scripts/buildsystems/vcpkg.cmake` in the same shell used for configure. |
| vcpkg cannot find the baseline | Use a full checkout with the pinned commit's history, not a shallow clone. |
| Visual Studio generator unavailable | Install Visual Studio 2022 and its C++ workload; the presets name that generator explicitly. |
| `cmake`, `ctest` or `cpack` not found | Use the developer shell or add the installed CMake tools to PATH. |
| Missing `<format>` on Linux | Check the standard library selected by Clang as well as the compiler version. |
| Wrong cached generator or toolchain | Configure a fresh build directory or use `cmake --fresh --preset <configure-preset>` after correcting the setup. |
| Release fails on a warning | Fix the warning; non-Debug configurations enable warnings as errors. |
| Cache tests skip | Set the corresponding `RS2004_CACHE_DIR*` variable to a matching cache layout before invoking CTest. |
| Built client cannot find data | Launch from the repository root or extracted package directory; relative paths use the working directory. |

## Writing stdlib runtime specs

1. Put it in `tests/Stdlib/rs2b0t/quests/test_<quest>_<area>_runtime.py`. New files are picked up without a rebuild.
2. Build the world from `Scene` in `tests/Stdlib/rs2b0t/spec.py`, which fakes the pack, worn items, locs, NPCs, ground
   items, messages, chat, walking and the clock. A failed `delay_until` costs its whole timeout, so a leg's own deadlines
   expire as they do live.
3. Take each leg through its success and each of its failures, asserting on the outcome rather than only running the
   lines. `test_touristtrap_legs_runtime.py` and `test_legends_trials_runtime.py` are the models to follow.
4. Run the spec alone, then lint it:

   ```sh
   build/windows-script-coverage/Debug/Rs2004HeadlessTests.exe "rs2b0t's ported Python tests pass" -c test_<name>.py
   python -I tools/port/lint.py tests/Stdlib/rs2b0t/quests/test_<name>.py
   ```

To see one spec's coverage without a full run, set `RS2004_SCRIPT_COVERAGE_DIR` to an empty folder for that command, and
compare the JSON profiles it writes with `build/windows-script-coverage/script-coverage/manifest.json`.

Two pocketpy traps catch these specs:

- A closure captures an enclosing local when it's defined. A sibling function defined later is a `NameError`, and
  rebinding a local afterwards isn't seen, so define callees first and build effects in a helper for each object.
- Default arguments must be literals, so `stage=STAGE.STARTED` won't load.

Optional behavioral coverage is tracked in [#62](https://github.com/ineedbots/lc-headless/issues/62).
The enforced 95% floor is already met; prioritize meaningful missing outcomes rather than unreachable
guards or a blanket 100% target. Bot scripts under `scripts/` are outside the embedded stdlib trace.
For live acceptance, use a scratch client configuration and accounts folder against the local engine,
never the user's accounts. Record engine/client SHAs, tick duration, seeded prerequisites and logs;
accelerated runs do not demonstrate 600 ms throughput.
The [phase 16 end-to-end guide](../e2e/phase16/README.md) covers all eighteen F2P
quests, including both Shield of Arrav gangs and earned quest-point gates.
The [phase 17g end-to-end guide](../e2e/phase17g/README.md) preserves the local-289
setup and rerun commands for Hero's Quest, Temple of Ikov and The Fremennik Trials.
The [phase 17a end-to-end guide](../e2e/phase17a/README.md) runs the twelve
introductory members quests on separate scratch accounts.
The [phase 17b end-to-end guide](../e2e/phase17b/README.md) covers nine more
members quests, each on its own account, including Scorpion Catcher's barcrawl.

### Revision 291 cache checks

Set `RS2004_CACHE_DIR_291` to the matching engine `data/pack` folder, containing
`main_file_cache.dat` and its index files. For example, in PowerShell:

```powershell
$env:RS2004_CACHE_DIR_291 = "C:/servers/291/engine/data/pack"
ctest --preset windows-debug -L Revision291 --output-on-failure
```

The existing `RS2004_CACHE_DIR`, `RS2004_CACHE_DIR_274` and
`RS2004_CACHE_DIR_225` variables continue selecting their respective revisions.
