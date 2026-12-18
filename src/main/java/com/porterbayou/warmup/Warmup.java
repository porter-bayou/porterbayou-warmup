package com.porterbayou.warmup;

import cy.jdkdigital.jeistuff.recipe.LootRecipes;
import java.lang.System.Logger.Level;
import java.util.Set;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStartedEvent;

@Mod(value = "pbwarmup", dist = Dist.DEDICATED_SERVER)
public final class Warmup {
    private static final System.Logger LOG = System.getLogger("pbwarmup");
    // Upstream's first 1.21.1 release identifies itself as 1.21.0-1.0.0.
    private static final Set<String> SUPPORTED = Set.of(
        "1.21.0-1.0.0", "1.21.1-1.1.0", "1.21.1-1.1.1", "1.21.1-1.2.0",
        "1.21.1-1.2.1", "1.21.1-1.3.0", "1.21.1-1.4.0", "26.1.2-1.3.0"
    );
    private static final String PREFIX = "[Porter Bayou Warmup] ";

    public Warmup() {
        var mod = ModList.get().getModContainerById("jeistuff");
        if (mod.isEmpty()) return;
        String version = mod.get().getModInfo().getVersion().toString();
        if (!SUPPORTED.contains(version)) {
            LOG.log(Level.INFO, "Skipping untested JEI Stuff version " + version);
            return;
        }

        // Ars Nouveau registers caster tomes during ServerStartedEvent, after vanilla's Done line.
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, ServerStartedEvent.class, Warmup::prewarm);
    }

    private static void prewarm(ServerStartedEvent event) {
        // Use the same server-thread cache as datapack sync. JEI Stuff owns invalidation.
        var overworld = event.getServer().overworld();
        LOG.log(Level.INFO, PREFIX + "Preparing JEI recipe cache.");
        long start = System.nanoTime();
        try {
            int count = LootRecipes.getAllLootRecipes(overworld).size();
            if (count == 0) {
                LOG.log(Level.WARNING, PREFIX + "JEI Stuff returned no loot recipes; cache remains cold");
                return;
            }
            long millis = (System.nanoTime() - start) / 1_000_000;
            LOG.log(Level.INFO, PREFIX + "Warmed " + count + " JEI Stuff loot recipes in " + millis + " ms");
        } catch (RuntimeException | LinkageError failure) {
            // An optional optimization must not prevent normal login-time collection.
            logFailure(failure);
        }
    }

    static void logFailure(Throwable failure) {
        LOG.log(Level.WARNING, PREFIX + "JEI Stuff warmup failed (" + failure.getClass().getSimpleName()
                + "); leaving datapack sync unchanged");
        LOG.log(Level.DEBUG, PREFIX + "JEI Stuff warmup failure details", failure);
    }
}
