import com.mojang.authlib.GameProfile;
import io.netty.channel.ChannelHandler;
import io.netty.channel.embedded.EmbeddedChannel;
import java.lang.reflect.Field;
import java.util.*;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.NonNullList;
import net.minecraft.gametest.framework.*;
import net.minecraft.network.Connection;
import net.minecraft.network.protocol.PacketFlow;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.CommonListenerCookie;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.*;
import net.minecraft.world.scores.*;

/**
 * Drives a mock player on the GameTest server: right-click, hold, release,
 * double-tap sneak, reloads, recipes. Started by tools/java_test/run_tests.py.
 * Prints "[H] PASS ..." / "[H] FAIL ..." lines.
 */
public class Harness {
    static MinecraftServer server;
    static ServerLevel level;
    static ServerPlayer player;
    static int h = 0;
    static int fails = 0;

    static void log(String s) { System.out.println("[H] " + s); }
    static void check(boolean ok, String what) { if (!ok) fails++; log((ok ? "PASS " : "FAIL ") + what); }

    static int run(String cmd) {
        int[] r = {Integer.MIN_VALUE};
        CommandSourceStack src = server.createCommandSourceStack().withSuppressedOutput().withCallback((ok, v) -> r[0] = v);
        server.getCommands().performPrefixedCommand(src, cmd);
        return r[0];
    }
    static int score(ScoreHolder holder, String obj) {
        Objective o = server.getScoreboard().getObjective(obj);
        ReadOnlyScoreInfo i = server.getScoreboard().getPlayerScoreInfo(holder, o);
        return i == null ? Integer.MIN_VALUE : i.value();
    }
    static int ps(String obj) { return score(player, obj); }
    static int ammo(String a) { return run("clear tester *[custom_data~{guns:{ammo:\"" + a + "\"}}] 0"); }
    static int zhp() { return run("data get entity @e[tag=h.z,limit=1] Health 100"); }
    static void use() { player.gameMode.useItem(player, level, player.getMainHandItem(), InteractionHand.MAIN_HAND); }
    static void release() { player.releaseUsingItem(); }

    static int hpBefore, magBefore;

    static void step() {
        h++;
        if (player != null) player.doTick();
        // A freshly summoned mob is not visible to selectors until its chunk's entities
        // are loaded, which can take a few ticks: keep trying to give it 1000 health.
        if (h > 150 && h < 205 && zhp() > 0 && zhp() != 100000) {
            run("attribute @e[tag=h.z,limit=1] minecraft:armor base set 0");
            run("attribute @e[tag=h.z,limit=1] minecraft:max_health base set 1000");
            run("data merge entity @e[tag=h.z,limit=1] {Health:1000f}");
        }
        switch (h) {
            case 100 -> run("forceload add -16 -16 48 16");
            case 150 -> {
                GameProfile p = new GameProfile(UUID.randomUUID(), "tester");
                CommonListenerCookie cookie = CommonListenerCookie.createInitial(p, false);
                player = new ServerPlayer(server, level, p, cookie.clientInformation());
                Connection c = new Connection(PacketFlow.SERVERBOUND);
                new EmbeddedChannel(new ChannelHandler[]{c});
                server.getPlayerList().placeNewPlayer(c, player, cookie);
                run("gamemode survival tester");
                run("fill -3 194 -6 30 199 6 minecraft:stone");
                run("fill -3 200 -6 30 210 6 minecraft:air");
                run("kill @e[type=!player]");
                run("tp tester 0.5 200 0.5 -90 0");
                run("clear tester");
                run("summon minecraft:husk 6.5 200 0.5 {Tags:[\"h.z\"],NoAI:1b,PersistenceRequired:1b,Silent:1b}");
                run("loot give tester loot guns:items/assault_rifle");
                run("loot give tester loot guns:items/rifle_rounds");
                log("player created, held item: " + player.getMainHandItem());
            }
            case 152 -> check(ps("guns.init") == 1 && ps("guns.held") == 1, "player initialised and AR detected (held=" + ps("guns.held") + ")");
            case 155 -> use();
            case 156 -> release();
            case 157 -> check(ps("guns.rgun") == 1, "clicking an empty AR starts a reload (rgun=" + ps("guns.rgun") + ")");
            case 205 -> check(zhp() == 100000, "target husk ready with 1000 health (" + zhp() / 100.0 + ")");
            case 206 -> check(ps("guns.mag_ar") == 30 && ammo("rifle") == 34, "AR reload: mag=" + ps("guns.mag_ar") + " (30), rounds left=" + ammo("rifle") + " (34)");
            case 209 -> { hpBefore = zhp(); magBefore = ps("guns.mag_ar"); log("pitch before " + player.getXRot()); }
            case 210 -> use();
            case 230 -> release();
            case 236 -> {
                int shots = magBefore - ps("guns.mag_ar");
                check(shots >= 9 && shots <= 12, "holding Use 20 ticks fires full auto: " + shots + " shots");
                check(zhp() < hpBefore, "target took " + (hpBefore - zhp()) / 100.0 + " damage from " + shots + " shots");
                check(player.getXRot() < -1, "recoil kicked the view up: pitch " + player.getXRot());
                run("tp tester 0.5 200 0.5 -90 0");
            }
            case 240 -> { magBefore = ps("guns.mag_ar"); hpBefore = zhp(); use(); }
            case 241 -> release();
            case 252 -> check(magBefore - ps("guns.mag_ar") == 3, "a single click fires a 3-round burst: " + (magBefore - ps("guns.mag_ar")));
            case 255 -> player.setShiftKeyDown(true);
            case 257 -> player.setShiftKeyDown(false);
            case 259 -> player.setShiftKeyDown(true);
            case 261 -> player.setShiftKeyDown(false);
            case 263 -> check(ps("guns.rgun") == 1, "double-tap sneak starts a reload (rgun=" + ps("guns.rgun") + ")");
            case 315 -> check(ps("guns.mag_ar") == 30, "double-tap reload refilled the AR: mag=" + ps("guns.mag_ar") + ", rounds left=" + ammo("rifle"));
            case 320 -> {
                run("item replace entity tester weapon.mainhand with minecraft:air");
                run("loot replace entity tester weapon.mainhand loot guns:items/revolver");
                run("loot give tester loot guns:items/revolver_rounds");
            }
            case 322 -> check(ps("guns.held") == 2, "revolver detected (held=" + ps("guns.held") + ")");
            case 330 -> use();
            case 331 -> release();
            case 390 -> check(ps("guns.mag_rv") == 6 && ammo("revolver") == 58, "revolver reload: mag=" + ps("guns.mag_rv") + " rounds left=" + ammo("revolver"));
            case 395 -> { hpBefore = zhp(); use(); }
            case 415 -> release();
            case 418 -> {
                check(ps("guns.mag_rv") == 5, "holding Use on the revolver fires once (semi-auto): mag=" + ps("guns.mag_rv"));
                check(zhp() < hpBefore, "revolver hit for " + (hpBefore - zhp()) / 100.0);
                run("tp tester 0.5 200 0.5 -90 0");
            }
            case 420 -> {
                run("loot replace entity tester weapon.mainhand loot guns:items/sniper_rifle");
                run("loot give tester loot guns:items/sniper_rounds");
            }
            case 425 -> use();
            case 426 -> release();
            case 430 -> check(ps("guns.rgun") == 3, "empty sniper starts a reload on release (rgun=" + ps("guns.rgun") + ")");
            case 495 -> check(ps("guns.mag_sn") == 5, "sniper reload: mag=" + ps("guns.mag_sn") + " rounds left=" + ammo("sniper"));
            case 500 -> { hpBefore = zhp(); use(); log("scoping: isUsingItem=" + player.isUsingItem() + " item=" + player.getUseItem()); }
            case 510 -> check(ps("guns.mag_sn") == 5, "no shot while scoped (mag=" + ps("guns.mag_sn") + ", aim=" + ps("guns.aim") + ")");
            case 520 -> release();
            case 525 -> {
                check(ps("guns.mag_sn") == 4, "releasing the scope fires: mag=" + ps("guns.mag_sn"));
                int dmg = hpBefore - zhp();
                check(dmg >= 2800, "scoped sniper hit for " + dmg / 100.0 + " (28 body / 56 head)");
            }
            case 530 -> crafting();
            case 535 -> {
                run("clear tester");
                run("loot replace entity tester weapon.mainhand loot guns:items/assault_rifle");
                run("scoreboard players set tester guns.mag_ar 0");
            }
            case 560 -> use();
            case 561 -> release();
            case 565 -> check(ps("guns.msgid") == 1 && ps("guns.rgun") == 0, "no ammo: message shown, no reload (msgid=" + ps("guns.msgid") + ")");
            case 570 -> log("DONE fails=" + fails);
            default -> {}
        }
    }

    static ItemStack s(net.minecraft.world.item.Item i) { return i == null ? ItemStack.EMPTY : new ItemStack(i); }

    static void craft(String name, net.minecraft.world.item.Item[] grid, int w, String expectId, int expectCount) {
        List<ItemStack> items = new ArrayList<>();
        for (var i : grid) items.add(s(i));
        CraftingInput in = CraftingInput.of(w, grid.length / w, items);
        var r = server.getRecipeManager().getRecipeFor(RecipeType.CRAFTING, in, level);
        if (r.isEmpty()) { check(false, "recipe " + name + ": no match"); return; }
        ItemStack out = r.get().value().assemble(in);
        String cd = String.valueOf(out.get(net.minecraft.core.component.DataComponents.CUSTOM_DATA));
        check(cd.contains(expectId) && out.getCount() == expectCount,
              "recipe " + name + " -> " + out.getCount() + "x " + out.getItem() + " " + cd + " model=" + out.get(net.minecraft.core.component.DataComponents.ITEM_MODEL));
    }

    static void crafting() {
        var I = Items.IRON_INGOT; var F = Items.FLINT; var N = Items.IRON_NUGGET; var S = Items.SPYGLASS; net.minecraft.world.item.Item E = null;
        craft("revolver", new net.minecraft.world.item.Item[]{I, I, F, I, I, E}, 2, "revolver", 1);
        craft("revolver mirrored", new net.minecraft.world.item.Item[]{I, I, I, F, E, I}, 2, "revolver", 1);
        craft("assault rifle", new net.minecraft.world.item.Item[]{E, I, I, I, F, I, I, I, E}, 3, "assault_rifle", 1);
        craft("sniper rifle", new net.minecraft.world.item.Item[]{E, S, E, I, I, I, I, F, I}, 3, "sniper_rifle", 1);
        craft("revolver rounds", new net.minecraft.world.item.Item[]{N, N}, 1, "revolver", 8);
        craft("rifle rounds", new net.minecraft.world.item.Item[]{N, N, N, N}, 2, "rifle", 24);
        craft("sniper rounds", new net.minecraft.world.item.Item[]{N, N, N}, 1, "sniper", 4);
        var r = server.getRecipeManager().getRecipeFor(RecipeType.CRAFTING,
                CraftingInput.of(3, 3, List.of(s(N), s(N), s(N), s(N), s(N), s(N), s(N), s(N), s(N))), level);
        check(r.isPresent() && r.get().value().assemble(CraftingInput.of(3, 3, List.of(s(N), s(N), s(N), s(N), s(N), s(N), s(N), s(N), s(N)))).is(Items.IRON_INGOT),
              "vanilla 9 nuggets -> iron ingot still works");
    }

    public static void main(String[] args) throws Exception {
        Thread t = new Thread(() -> {
            try {
                Field f = GameTestTicker.class.getDeclaredField("testInfos");
                f.setAccessible(true);
                while (true) {
                    Collection<?> infos = (Collection<?>) f.get(GameTestTicker.SINGLETON);
                    if (!infos.isEmpty()) {
                        GameTestInfo info = (GameTestInfo) infos.iterator().next();
                        level = info.getLevel();
                        server = level.getServer();
                        server.execute(() -> server.addTickable(Harness::step));
                        log("hooked into server");
                        return;
                    }
                    Thread.sleep(20);
                }
            } catch (Exception e) { e.printStackTrace(); }
        });
        t.setDaemon(true);
        t.start();
        net.minecraft.SharedConstants.tryDetectVersion();
        GameTestMainUtil.runGameTestServer(args, s -> {});
    }
}
