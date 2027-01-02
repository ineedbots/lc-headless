# In Search of the Myreque AIOQuester acceptance

Runs the real `AIOQuester` on one fresh scratch account with the prerequisite
quest chain seeded complete (Restless Ghost, Priest in Peril, Nature Spirit) and
the quest kit (steel weapons, planks, nails, hammer, empty druid pouch and Mort
myre fungi) in the bank. The target quest starts unstarted and earns two quest
points live (7 total).

```sh
python3 e2e/routequest_aio/run.py prepare \
  --run-dir build/e2e/routequest-aio-1 \
  --server-dir ../Server/engine \
  --server-port 8888 \
  --cache-dir ../Server/engine/data/pack \
  --client build/clean/Rs2004Headless \
  --prefix rqa
python3 e2e/routequest_aio/run.py seed --run-dir build/e2e/routequest-aio-1 --client build/clean/Rs2004Headless
python3 e2e/routequest_aio/run.py run --run-dir build/e2e/routequest-aio-1 --client build/clean/Rs2004Headless
```
