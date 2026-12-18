# Porter Bayou Warmup

Warmup runs [JEI Stuff](https://www.curseforge.com/minecraft/mc-mods/jei-stuff)'s server-side loot scan during dedicated server startup instead of during the first player's login. JEI Stuff is a separate mod from Just Enough Items (JEI) and must remain installed on the server.

![Stock JEI Stuff first scans loot when a player joins. Warmup runs the scan at server startup, so the first login can use the cache. Both reuse it on reconnect.](benchmarks/scan-timing.png)

The server has more work to do before it is ready, so a player who joins immediately may not save time overall. Warmup does not speed up client-side JEI startup, terrain generation, reconnects, or steady-state TPS. It targets the server-side scan reported as `JEIStuff walked` in the log, not the client's `Starting JEI took … seconds` delay.

[Porter Bayou](https://porterbayou.com/) also publishes terrain generation tests in its [ATM10 server hosting guide](https://porterbayou.com/help/atm10-server-hosting). Warmup measurements are below and in the [benchmark notes](benchmarks/README.md).

## Install

1. Check the versions below and keep JEI Stuff installed on the server.
2. Download [pbwarmup-0.2.2.jar](https://github.com/porter-bayou/porterbayou-warmup/releases/download/v0.2.2/pbwarmup-0.2.2.jar) and put it in the server's `mods` directory, replacing any older Warmup JAR. Players do not need it.
3. Restart the server. Look for `[Porter Bayou Warmup] Preparing JEI recipe cache.` and then `Warmed … JEI Stuff loot recipes in … ms`. The server can print `Done` before this work finishes.

| Minecraft | NeoForge builds | JEI Stuff releases tested |
|---|---|---|
| 1.21.1 | 21.1.181 and later 21.1.x | 1.0.0, 1.1.0, 1.1.1, 1.2.0, 1.2.1, 1.3.0, 1.4.0 |
| 26.1.2 | 26.1.2.71 and later 26.1.2.x | 1.3.0 |

On NeoForge 21.1.180, JEI Stuff 1.4.0 registers its configuration listener on the wrong event bus and the server fails to start, even without Warmup. All seven JEI Stuff releases passed login, reconnect and `/reload` on 21.1.181. On Minecraft 26.1.2, the first stable NeoForge build (.71) worked. Other mods, including JEI itself if installed on the server, can require a newer build. These minimums do not mean every intervening build was tested.

The first 1.21.1 JEI Stuff release identifies itself as `1.21.0-1.0.0`; Warmup accepts that exact identifier. The mod descriptor excludes other Minecraft and NeoForge builds. If JEI Stuff is absent or its version is unknown, Warmup skips collection. Vanilla, Fabric, Quilt and Forge are not targets.

<a name="what-i-measured"></a>

## Measurements

**The benchmarks and compatibility runs below used 0.2.0 and earlier builds.** Version 0.2.1 keeps the same startup hook and loot collector, changes the JAR metadata, and moves exception details to debug logs. Check those logs for private paths before sharing them.

The 0.2.0 release check used All the Mods 10 **8.7**, Minecraft **1.21.1**, NeoForge **21.1.268**, JEI Stuff **1.4.0**, JEI **19.76.1.484**, and a real matching modded client. Each side had a fresh world, server JVM and client; both ran on the same server hardware without C2ME. This is **one new run per side**, not a speed guarantee.

![Server ticks in the first 20 seconds after connecting. The gap around login shrank from 9.738 seconds on stock to 2.273 seconds with Warmup 0.2.0. A separate 3.702-second pause came later.](benchmarks/server-ticks.png)

| Timing | Without Warmup | With 0.2.0 |
|---|---:|---:|
| Server recipe collection during first login | 7.851 s | 0.501 s |
| Server player admission | 8.550 s | 1.066 s |
| Tick gap surrounding admission | 9.738 s | 2.273 s |
| Longest tick gap during the join | 9.738 s | 3.702 s |
| Connect screen to first world frame | 46.711 s | 38.592 s |
| Client-side JEI startup | 25.120 s | 25.310 s |
| Server launch to first tick | 159.218 s | 171.143 s |
| Reconnect to first world frame | 27.168 s | 28.492 s |

The first world frame arrived 8.119 seconds sooner in that pair. Warmup itself spent 6.751 seconds preparing 1,613 loot recipes from 2,597 tables; launch to first tick was 11.925 seconds longer, including differences outside that work. Both servers logged 0 ms for recipe collection on reconnect. The longest remaining join pause with Warmup was after admission.

These clocks overlap: collection is inside admission, and client and server work can overlap. Do not add the savings. The world-frame measurement is a proxy, not a measurement of input responsiveness. Tick gaps include waits and scheduling; this was not a sustained TPS test with other players online.

<a name="did-that-happen-every-time"></a>

### Earlier 0.1.1 runs

An **earlier, separate 0.1.1 experiment** used the same late startup hook: three independent fresh boots per arm, collected in blocks rather than randomized pairs. These are not extra 0.2.0 samples.

![First-login recipe collection on three stock boots took 7.326, 7.212 and 7.453 seconds. With Warmup 0.1.1 it took 0.433, 0.454 and 0.527 seconds.](benchmarks/first-logins.png)

Median server collection went from 7.326 to 0.454 seconds, the median admission tick gap from 9.273 to 2.257 seconds, and the median first world frame improved by 2.759 seconds. Across those six boots, client JEI startup ranged from 23.94 to 32.15 seconds. The server-side result was more consistent than the player's elapsed time.

The [benchmark notes](benchmarks/README.md) cover all eight boots, tick traces, compatibility cases and the method. Run `python3 benchmarks/report.py` from the project root to recalculate the comparisons.

## What happens under the hood

Warmup calls JEI Stuff's loot collector on the server thread at the lowest priority of NeoForge's `ServerStartedEvent`, after normal-priority handlers have had a chance to register items. It uses no mixins, separate cache, client changes or background world access. JEI Stuff controls cache invalidation; after `/reload`, its normal collection runs again. If warmup fails, normal login-time collection remains available.

![Warmup primes the cache once at startup. The first join reads it. On /reload, JEI Stuff rebuilds the cache itself for the next join.](benchmarks/cache-lifecycle.png)

The [48 small-server compatibility boots](benchmarks/compatibility.csv) covered login, reconnect, startup without JEI Stuff, and delivery after reload when installed. All 90 comparisons of delivered loot recipe IDs against their controls matched. These results do not guarantee the same speed or behavior in every pack.

In the full ATM10 release comparison, both clients saw 1,455 loot sources and 2,044 distinct drop item types **by count**, but the item sets were not identical. Ten item types appeared only on each side, and drop details differed for 225 sources. Some modifiers use random chances, and some differences recurred across boots. The results do not establish that loot previews are identical or that every mod has finished registering data by this hook. They describe recipes sent to JEI, not actual chest contents.

## Build

Use JDK 21 and a Prism Launcher installation containing Minecraft 1.21.1, NeoForge 21.1.268 and the original JEI Stuff 1.4.0 JAR. The script checks the dependency's SHA-256. The resulting Java 21 bytecode also ran on the tested Java 25 server.

```sh
export JAVA_HOME=/path/to/jdk-21
bash build.sh /path/to/PrismLauncher/libraries /path/to/jeistuff-1.21.1-1.4.0.jar
```

The build writes `build/pbwarmup-0.2.2.jar`. Compare its SHA-256 with the one on the [0.2.2 release page](https://github.com/porter-bayou/porterbayou-warmup/releases/tag/v0.2.2).
