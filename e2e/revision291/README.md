# Revision 291 live acceptance

Run from the repository root with a built Release client and a local, packed
291 engine/content checkout. Each preparation creates fresh scratch characters.
Generated credentials, databases, logs and results stay under ignored `build/`.

`prepare_server.py` copies the engine source, packed data, configuration and
database into a new folder. Dependencies and public assets are linked read-only
by convention; the reference checkout is not edited. The copy uses web port
8091, TCP port 43691 and management port 8891. Check those ports are free first.
It records the base engine/content commits and copied source hashes in
`provenance.json`; the shared launcher includes that provenance in run manifests.

```powershell
python e2e/revision291/prepare_server.py --target build/e2e/291-acceptance-server --transform-fixture
$serverRoot = (Resolve-Path build/e2e/291-acceptance-server).Path
Start-Process node -ArgumentList @('--import', 'tsx', 'src/app.ts') -WorkingDirectory $serverRoot -WindowStyle Hidden -RedirectStandardOutput "$serverRoot/server.log" -RedirectStandardError "$serverRoot/server-stderr.log"
```

The explicit `--transform-fixture` enables transmission of varps 399 and 400 in
the copied engine. The supplied 291 content defines these as non-transmitting
placeholders, even though its new NPC/scenery definitions select on them. Without
this fixture, the reference browser client and headless client cannot observe
their changes. It does not change cache bytes or client decoding. Omit the flag
when checking the unmodified engine; transformation assertions then cannot pass.

The smoke scenario checks HTTP CRC fetching, login, Slayer XP, NPC varp/varbit
forms and disappearance, scenery varp forms, walking, bank withdrawal/deposit,
equipment, the lamp interface and real combat XP. It deliberately disables
automatic random-event handling so that its explicitly controlled lamp test
keeps its generator. Native tests cover collision, reset/default selectors,
account isolation, malformed records, packet payloads and TCP/WS reconnects.

```powershell
python e2e/revision291/run.py prepare --run-dir build/e2e/291-smoke --server-dir build/e2e/291-acceptance-server --cache-dir build/e2e/291-acceptance-server/data/pack --server-port 8091 --operator-port 8991 --natural-run
python e2e/revision291/run.py seed --run-dir build/e2e/291-smoke --timeout-minutes 3
python e2e/revision291/run.py run --run-dir build/e2e/291-smoke --timeout-minutes 5
```

Add `--quest` before the subcommand to run the existing AIOQuester for Cook's
Assistant on a separate fresh character. Use a different run directory and
operator port. Preparation seeds basic stats, money and empty bucket/pot tools;
it does not set quest progress or supply the target ingredients. The bot gathers
the ingredients, completes the quest and returns to bank. Random-event handling
remains enabled for this case. Neither scenario enables infinite run; the engine
uses normal 600 ms ticks. A single quest pass does not establish full quest-suite
parity or support for new 291 quests or Slayer automation.

Each run retains script hashes, binary hashes, engine/content provenance and
per-session results. For a frozen review run, copy the executable to its own
ignored path and pass `--client` during preparation. Successful results require
an explicit passing `E2E_RESULT` and a clean client exit/logout. Failed or
interrupted attempts remain evidence, and retries use fresh directories/accounts.
