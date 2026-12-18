# Measuring the first join

The question is whether the dedicated server keeps ticking while the first player connects. A second question is how soon that player sees the world. Those clocks measure different things.

## Inspect the data

Run `python3 benchmarks/report.py` from the project root. Python 3.9 or newer is sufficient. It checks continuity and recalculates every maximum tick gap from [the tick samples](ticks.csv), then compares the [per-boot measurements](atm10.csv). Times in the CSVs are milliseconds. A blank means not measured. Zero is a measured value or, for `warmup_ms` on stock, no warmup phase.

Two comparisons are intentionally separate:

- **Release check:** R1 (Warmup 0.2.0) then S4 (stock). One fresh JVM, world and client per arm. A single comparison can confirm the code path, not establish a speed guarantee.
- **Earlier repeatability check:** S1–S3 (stock) and W1–W3 (0.1.1), three independent boots per arm. These are medians, not the best boot. The older build uses the same late server-start hook with a narrower version list. These runs were collected in separate blocks, not randomized or paired. They are not additional 0.2.0 samples.

Stock means the pack without Warmup. Both arms include the same measurement mods. No C2ME. Earlier exploratory hooks that ran before item registration finished are not this implementation and are excluded from both comparisons.

## Repeat the workload

1. Use All the Mods 10 **8.7**, Minecraft **1.21.1**, NeoForge **21.1.268**, Java 21, JEI Stuff **1.4.0** and JEI **19.76.1.484**. Start with fresh copies of the same server template, no saved world. Use a fixed seed of `20261106`, view distance 8, simulation distance 5 and `sync-chunk-writes=false`. Add Warmup only to the treatment server. Do not put it on the client.
2. Run both configurations alone on the same isolated test host. We used two physical cores (four logical CPUs), local NVMe storage and a 12 GiB memory limit with Java `-Xms1G -Xmx9830M`. Both runs used the same measurement helpers. This is a lab profile, not a claim about a rental tier.
3. Record the start of the launch, the server's `Done` message and the first `ServerTickEvent.Post`. Record tick number and wall-clock milliseconds at every Post event into a buffer flushed off-thread. A modded server may print `Done` **before** its startup handlers finish. Verify a tick, a console `list` response and a status/pong exchange before connecting. No player should have joined yet.
4. Launch a fresh, matching client and connect automatically over the same low-latency network path. We used Java 21 with an 8 GiB heap and six logical processors, 854 × 480, a 60 fps cap and render distance 10. Capture the time the connection screen opens and the first post-render callback with no open screen or overlay, a player and level present, and the player's chunk loaded. This is a world-frame proxy, not a measurement of input responsiveness. It excludes launching the client itself.
5. Save the decoded JEI Stuff batches after that frame. Disconnect after five seconds in world, then reconnect from the same JVM about 4.5 seconds later. Check that every batch arrived and that sorted recipe IDs, re-encoded payloads and JSON values agree between joins on that boot. Repeat the measurement from a **new** server JVM for each cold sample. A reconnect is not a new cold sample.
6. For the release check, issue `/reload` after the second disconnect. Verify a fresh JEI Stuff loot walk and successful save and shutdown. Reload tests invalidation; it is not another first join.

## Reading a row

- `done_ms` and `first_tick_ms` are elapsed since launch. `warmup_ms` is only Warmup's own time inside startup. Adding it to `first_tick_ms` would count it twice.
- `*_collect_ms` is JEI Stuff's server-side `Collecting … recipes took …ms` log. It includes more than loot. `*_admit_ms` runs from the server's `logged in with entity` message to `joined the game`. Collection is inside admission, so the two savings **must not be added**.
- `first_login_gap_ms` is the interval between the two consecutive server tick callbacks surrounding admission. The calculator finds the interval containing `first_login_offset_ms` (the server login message, relative to the client's connect action) and checks that `joined the game` is inside it. Both ends of the interval and both log events are on the server clock.
- `first_gap_ms` and `repeat_gap_ms` are the longest intervals between consecutive server tick callbacks both inside each client's connect-to-world window. The longest pause can occur **after** admission. A gap includes waits and scheduling, not just CPU work. Each [trace](ticks.csv) uses milliseconds relative to the start of that connection, adjusted by the clock offset estimated from the lowest round-trip of 14 samples. Join 1 is the first login and join 2 is the reconnect. A normal 20 TPS interval is about 50 ms. This is not a sustained TPS benchmark or a test with other players online.
- `*_world_ms` is the client measurement in step 4. `*_client_jei_ms` is JEI's own `Starting JEI took … seconds` timer on the client. Client and server phases can overlap. Do not add them or subtract one to estimate a hypothetical speedup.
- `tables` and `loot_recipes` are JEI Stuff's first reported loot walk. `all_recipes` includes other categories. `loot_sources` counts distinct category/source combinations; `item_types` counts distinct drop item IDs. `parchment_sources` and `tome_sources` count sources for Ars Additions' imbued spell parchment and Ars Nouveau's caster tome, respectively. An early prototype missed these registrations, which is why the release uses a late handler.

## Compatibility is a separate experiment

[Compatibility cases](compatibility.csv) are 48 small native NeoForge server boots with a local protocol client. They are **not** ATM10 speed samples. The client negotiated JEI Stuff's channel, confirmed a spawn and terrain, received the batches on initial login and reconnect, and received a new set after a live reload where JEI Stuff was installed. The three `absent` rows instead tested two logins without JEI Stuff; no collection or recipe delivery was expected.

`stock` has JEI Stuff and JEI, `warm` adds Warmup, and `nojei` keeps Warmup and JEI Stuff but omits JEI on the server. The stock comparison checks the multiset of loot recipe IDs on all three deliveries, not every field in every drop. Five boots logged a transient missing NeoForge temporary config file during directory watching; affected rows are marked. All completed login, reconnect and clean shutdown.

The small worlds do not exercise every pack's loot modifiers. In ATM10, item-to-source associations vary, and some differences persisted across boots. Compare informational recipe data as well as counts when qualifying a new pack. Neither experiment measures what a player actually finds in a chest. These files contain numerical observations only, not third-party mod files, game assets or player logs.
