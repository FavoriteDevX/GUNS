// @ts-check
/**
 * GUNS: Depths of Danger - gameplay script.
 *
 * Hitscan ballistics with spread, headshots, armour-piercing sniper rounds,
 * magazines + reloads with staged foley, scopes, recoil, tracers, impacts,
 * glass shattering, casings and a small ammo HUD.
 *
 * Controls
 *   Use (right click / tap)     fire  (Assault Rifle: hold for full auto)
 *   Double-tap Sneak            reload
 *   Hold Sneak                  steady aim (Sniper Rifle: scope zoom)
 */
import { world, system, Player, EntityDamageCause, EquipmentSlot, GameMode } from "@minecraft/server";
import { GUNS, DOUBLE_SNEAK_WINDOW, BREAK_GLASS, RICOCHET_CHANCE, IGNORED_ENTITIES } from "./config.js";

/** @typedef {import("./config.js").GunDef} GunDef */
/** @typedef {{ x: number, y: number, z: number }} Vec */
/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Block} Block */

// ------------------------------------------------------------------ vectors

/** @param {Vec} a @param {Vec} b @returns {Vec} */
const add = (a, b) => ({ x: a.x + b.x, y: a.y + b.y, z: a.z + b.z });
/** @param {Vec} a @param {Vec} b @returns {Vec} */
const sub = (a, b) => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z });
/** @param {Vec} a @param {number} s @returns {Vec} */
const mul = (a, s) => ({ x: a.x * s, y: a.y * s, z: a.z * s });
/** @param {Vec} a */
const length = (a) => Math.sqrt(a.x * a.x + a.y * a.y + a.z * a.z);
/** @param {Vec} a @returns {Vec} */
const normalize = (a) => {
  const l = length(a) || 1;
  return { x: a.x / l, y: a.y / l, z: a.z / l };
};
/** @param {Vec} a @param {Vec} b @returns {Vec} */
const cross = (a, b) => ({ x: a.y * b.z - a.z * b.y, y: a.z * b.x - a.x * b.z, z: a.x * b.y - a.y * b.x });

/**
 * Deviates a direction randomly inside a cone of `degrees` radius.
 * @param {Vec} dir @param {number} degrees @returns {Vec}
 */
function applySpread(dir, degrees) {
  if (degrees <= 0) return dir;
  const helper = Math.abs(dir.y) > 0.95 ? { x: 1, y: 0, z: 0 } : { x: 0, y: 1, z: 0 };
  const u = normalize(cross(dir, helper));
  const v = normalize(cross(u, dir));
  const r = Math.tan((degrees * Math.PI) / 180) * Math.sqrt(Math.random());
  const a = Math.random() * Math.PI * 2;
  return normalize(add(dir, add(mul(u, Math.cos(a) * r), mul(v, Math.sin(a) * r))));
}

// ------------------------------------------------------------------ state

/**
 * @typedef {Object} ReloadState
 * @property {string} gunId
 * @property {number} start
 * @property {number} end
 * @property {number} slot
 * @property {number} next  index of the next reload sound to play
 */

/**
 * @typedef {Object} PlayerState
 * @property {number} nextShot
 * @property {boolean} firing       use button held (automatic guns)
 * @property {number} burstUntil    tick until which a click-burst keeps firing
 * @property {number} lastTrigger
 * @property {string | undefined} held
 * @property {number} heldSlot
 * @property {number} equipTick
 * @property {boolean} sneak
 * @property {number} lastSneakTap
 * @property {boolean} scoped
 * @property {number} autoReloadAt
 * @property {number} lastBench
 * @property {ReloadState | undefined} reload
 * @property {Record<string, number> | undefined} counts   cached inventory counts
 * @property {string} msg          short notice shown instead of the HUD
 * @property {number} msgUntil
 */

/** @type {Map<string, PlayerState>} */
const states = new Map();

/** @param {Player} player @returns {PlayerState} */
function getState(player) {
  let st = states.get(player.id);
  if (!st) {
    st = {
      nextShot: 0,
      firing: false,
      burstUntil: 0,
      lastTrigger: -1,
      held: undefined,
      heldSlot: -1,
      equipTick: 0,
      sneak: false,
      lastSneakTap: -100,
      scoped: false,
      autoReloadAt: -1,
      lastBench: -100,
      reload: undefined,
      counts: undefined,
      msg: "",
      msgUntil: -1,
    };
    states.set(player.id, st);
  }
  return st;
}

/** entity id -> tick it last took bullet damage through applyDamage */
const lastHurt = new Map();

const TRACKED_ITEMS = new Set();
const AMMO_ITEMS = new Set();
for (const [id, def] of Object.entries(GUNS)) {
  TRACKED_ITEMS.add(id);
  TRACKED_ITEMS.add(def.ammo);
  AMMO_ITEMS.add(def.ammo);
}

// ------------------------------------------------------------------ helpers

/** @param {Player} player */
const isCreative = (player) => player.getGameMode() === GameMode.Creative;

/** @param {string} gunId */
const magKey = (gunId) => `guns:mag_${gunId.split(":")[1]}`;

/** @param {Player} player @param {string} gunId */
function getMag(player, gunId) {
  const v = player.getDynamicProperty(magKey(gunId));
  return typeof v === "number" ? v : 0;
}

/** @param {Player} player @param {string} gunId @param {number} n */
function setMag(player, gunId, n) {
  player.setDynamicProperty(magKey(gunId), n);
}

/** @param {Player} player */
function container(player) {
  return player.getComponent("minecraft:inventory")?.container;
}

/** @param {Player} player @returns {Record<string, number>} */
function scanInventory(player) {
  /** @type {Record<string, number>} */
  const counts = {};
  const inv = container(player);
  if (!inv) return counts;
  for (let i = 0; i < inv.size; i++) {
    const it = inv.getItem(i);
    if (it && TRACKED_ITEMS.has(it.typeId)) counts[it.typeId] = (counts[it.typeId] ?? 0) + it.amount;
  }
  return counts;
}

/** @param {Player} player @param {string} typeId */
function countItem(player, typeId) {
  return scanInventory(player)[typeId] ?? 0;
}

/**
 * Removes up to `amount` items of a type from the inventory.
 * @param {Player} player @param {string} typeId @param {number} amount
 * @returns {number} how many were removed
 */
function takeItem(player, typeId, amount) {
  const inv = container(player);
  if (!inv) return 0;
  let taken = 0;
  for (let i = 0; i < inv.size && taken < amount; i++) {
    const it = inv.getItem(i);
    if (!it || it.typeId !== typeId) continue;
    const use = Math.min(it.amount, amount - taken);
    taken += use;
    if (use >= it.amount) {
      inv.setItem(i, undefined);
    } else {
      it.amount -= use;
      inv.setItem(i, it);
    }
  }
  return taken;
}

/** @param {Player} player @returns {{ id: string, def: GunDef } | undefined} */
function heldGun(player) {
  const item = player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
  if (!item) return undefined;
  const def = GUNS[item.typeId];
  return def ? { id: item.typeId, def } : undefined;
}

/** @param {Dimension} dim @param {string} id @param {Vec} loc */
function particle(dim, id, loc) {
  try {
    dim.spawnParticle(id, loc);
  } catch {
    // unloaded chunk or particle limit: ignore
  }
}

/** @param {Dimension} dim @param {string} id @param {Vec} loc @param {number} [volume] @param {number} [pitch] */
function sound(dim, id, loc, volume = 1, pitch = 1) {
  try {
    dim.playSound(id, loc, { volume, pitch });
  } catch {
    // ignore
  }
}

/** @param {Player} player @param {string} id @param {number} [volume] */
function soundTo(player, id, volume = 1) {
  try {
    player.playSound(id, { volume });
  } catch {
    // ignore
  }
}

/** @param {Player} player @param {string} text */
function actionBar(player, text) {
  try {
    player.onScreenDisplay.setActionBar(text);
  } catch {
    // ignore
  }
}

/**
 * Shows a notice in the action bar for a while (the HUD would overwrite a
 * plain action bar message within a few ticks).
 * @param {Player} player @param {string} text @param {number} [ticks]
 */
function notify(player, text, ticks = 40) {
  const st = getState(player);
  st.msg = text;
  st.msgUntil = system.currentTick + ticks;
  actionBar(player, text);
}

/** @param {string} typeId */
function isGlass(typeId) {
  return typeId.includes("glass") && !typeId.includes("tinted");
}

const SOFT_HINTS = ["leaves", "wool", "dirt", "grass", "sand", "snow", "hay", "moss", "mud", "carpet", "sponge", "slime", "clay", "farmland", "podzol", "mycelium", "gravel"];
/** @param {string} typeId */
function isSoft(typeId) {
  return SOFT_HINTS.some((h) => typeId.includes(h));
}

/**
 * World-space hit point of a block raycast. faceLocation is documented as
 * relative to the block; this also copes with an absolute value.
 * @param {import("@minecraft/server").BlockRaycastHit} hit @returns {Vec}
 */
function blockHitPoint(hit) {
  const f = hit.faceLocation;
  /** @param {number} n */
  const inUnit = (n) => n >= -0.001 && n <= 1.001;
  return inUnit(f.x) && inUnit(f.y) && inUnit(f.z) ? add(hit.block.location, f) : { x: f.x, y: f.y, z: f.z };
}

// ------------------------------------------------------------------ damage

/**
 * Bullets arrive faster than Minecraft's 10-tick hurt cooldown, which would
 * swallow most automatic-fire damage. The first hit goes through applyDamage
 * (kill credit, aggro, hurt flash); hits inside the cooldown lower health
 * directly, and a lethal one is applied as a large credited hit.
 * @param {Entity} target @param {number} amount @param {Player} shooter
 */
function applyBulletDamage(target, amount, shooter) {
  const now = system.currentTick;
  const last = lastHurt.get(target.id);
  const health = target.getComponent("minecraft:health");
  const opts = { cause: EntityDamageCause.entityAttack, damagingEntity: shooter };
  if (last === undefined || now - last >= 10 || !health) {
    target.applyDamage(amount, opts);
    lastHurt.set(target.id, now);
    return;
  }
  const hp = health.currentValue;
  if (hp - amount <= 0) {
    target.applyDamage(hp + 1000, opts);
  } else {
    health.setCurrentValue(hp - amount);
  }
}

/**
 * @param {Player} shooter @param {Entity} target @param {Vec} point
 * @param {Vec} dir @param {GunDef} def @param {number} multiplier
 * @returns {boolean} whether the bullet actually hit something solid
 */
function hitEntity(shooter, target, point, dir, def, multiplier) {
  if (target instanceof Player) {
    const gm = target.getGameMode();
    if (gm === GameMode.Creative || gm === GameMode.Spectator) return false;
  }
  const tame = target.getComponent("minecraft:tameable");
  if (tame && tame.tamedToPlayerId === shooter.id) return false; // never shoot your own pets

  let headshot = false;
  try {
    headshot = point.y >= target.getHeadLocation().y - 0.28;
  } catch {
    // some entities have no head
  }
  const damage = def.damage * multiplier * (headshot ? def.headshot : 1);
  try {
    applyBulletDamage(target, damage, shooter);
    if (def.knockback > 0) target.applyKnockback({ x: dir.x * def.knockback, z: dir.z * def.knockback }, 0.05);
  } catch {
    // entity died or cannot be damaged
  }
  particle(target.dimension, "guns:hit_entity", point);
  soundTo(shooter, headshot ? "guns.headshot" : "guns.hit", headshot ? 1 : 0.8);
  return true;
}

// ------------------------------------------------------------------ ballistics

/**
 * @param {Dimension} dim @param {Vec} origin @param {Vec} dir @param {number} range
 * @returns {{ block: Block, point: Vec, distance: number } | undefined}
 */
function rayBlock(dim, origin, dir, range) {
  try {
    const hit = dim.getBlockFromRay(origin, dir, { maxDistance: range, includeLiquidBlocks: false, includePassableBlocks: false });
    if (!hit) return undefined;
    const point = blockHitPoint(hit);
    return { block: hit.block, point, distance: length(sub(point, origin)) };
  } catch {
    return undefined;
  }
}

/** @param {Dimension} dim @param {Vec} origin @param {Vec} dir @param {number} range */
function rayEntities(dim, origin, dir, range) {
  if (range <= 0) return [];
  try {
    return dim
      .getEntitiesFromRay(origin, dir, { maxDistance: range, excludeTypes: IGNORED_ENTITIES })
      .sort((a, b) => a.distance - b.distance);
  } catch {
    return [];
  }
}

/** @param {Dimension} dim @param {Block} block */
function shatter(dim, block) {
  const { x, y, z } = block.location;
  try {
    dim.runCommand(`setblock ${x} ${y} ${z} air destroy`);
    return true;
  } catch {
    return false;
  }
}

/** @param {Dimension} dim @param {Block} block @param {Vec} point @param {Vec} dir */
function impactBlock(dim, block, point, dir) {
  const p = add(point, mul(dir, -0.06));
  const typeId = block.typeId;
  particle(dim, "guns:impact_dust", p);
  const soft = isSoft(typeId);
  if (!soft) particle(dim, "guns:impact_sparks", p);
  if (!soft && Math.random() < RICOCHET_CHANCE) sound(dim, "guns.ricochet", p, 1, 0.9 + Math.random() * 0.2);
  else sound(dim, "guns.impact", p, soft ? 0.6 : 1, 0.85 + Math.random() * 0.3);
}

/**
 * Traces one bullet. Handles piercing, glass and impacts.
 * @param {Player} shooter @param {Vec} origin @param {Vec} dir @param {GunDef} def
 * @returns {Vec} where the bullet stopped
 */
function traceBullet(shooter, origin, dir, def) {
  const dim = shooter.dimension;
  const hitIds = new Set([shooter.id]);
  let start = origin;
  let travelled = 0;
  let pierceLeft = def.pierce;
  let multiplier = 1;

  for (let segment = 0; segment < 5; segment++) {
    const remaining = def.range - travelled;
    if (remaining <= 0.25) break;
    const block = rayBlock(dim, start, dir, remaining);
    const reach = block ? block.distance : remaining;

    for (const hit of rayEntities(dim, start, dir, reach)) {
      const entity = hit.entity;
      if (!entity.isValid || hitIds.has(entity.id)) continue;
      hitIds.add(entity.id);
      const point = add(start, mul(dir, hit.distance));
      if (!hitEntity(shooter, entity, point, dir, def, multiplier)) continue;
      if (pierceLeft <= 0) return point;
      pierceLeft--;
      multiplier *= 0.7;
    }

    if (!block) return add(start, mul(dir, remaining));
    travelled += block.distance;
    if (BREAK_GLASS && isGlass(block.block.typeId) && shatter(dim, block.block)) {
      start = add(block.point, mul(dir, 0.02));
      multiplier *= 0.85;
      continue;
    }
    impactBlock(dim, block.block, block.point, dir);
    return block.point;
  }
  return add(origin, mul(dir, travelled));
}

/** @param {Dimension} dim @param {Vec} from @param {Vec} to @param {GunDef} def */
function drawTracer(dim, from, to, def) {
  const delta = sub(to, from);
  const dist = length(delta);
  if (dist < 1.5) return;
  const dir = mul(delta, 1 / dist);
  const max = 160;
  let n = 0;
  for (let d = 1.2; d < dist && n < max; d += def.tracerStep, n++) {
    particle(dim, def.tracer, add(from, mul(dir, d)));
  }
}

/** @param {Player} player @param {string} gunId @param {GunDef} def @param {PlayerState} st */
function shoot(player, gunId, def, st) {
  const dim = player.dimension;
  const eye = player.getHeadLocation();
  const view = player.getViewDirection();

  let spread = player.isSneaking ? def.spreadAim : def.spread;
  if (def.scope) spread = st.scoped ? def.spreadAim : def.spread; // no-scope shots are wild
  const vel = player.getVelocity();
  if (Math.hypot(vel.x, vel.z) > 0.12 || !player.isOnGround) spread = Math.max(spread, 0.5) * 1.6;
  const dir = applySpread(view, spread);

  const right = Math.abs(view.y) > 0.97 ? { x: 1, y: 0, z: 0 } : normalize({ x: -view.z, y: 0, z: view.x });
  const muzzle = add(add(eye, mul(view, 0.9)), add(mul(right, st.scoped ? 0 : 0.28), { x: 0, y: st.scoped ? -0.05 : -0.2, z: 0 }));

  sound(dim, def.fireSound, muzzle, 1, 0.96 + Math.random() * 0.08);
  particle(dim, "guns:muzzle_flash", muzzle);
  particle(dim, "guns:muzzle_smoke", muzzle);
  try {
    player.runCommand(`camerashake add @s ${def.recoil.toFixed(2)} ${def.recoilTime.toFixed(2)} rotational`);
  } catch {
    // camera shake is cosmetic
  }

  const end = traceBullet(player, eye, dir, def);
  drawTracer(dim, muzzle, end, def);

  if (def.casingDelay >= 0) {
    const at = add(player.location, add(mul(right, 0.6), { x: 0, y: 0.1, z: 0 }));
    system.runTimeout(() => sound(dim, "guns.casing", at, 0.7, 0.9 + Math.random() * 0.25), def.casingDelay);
  }
  const cycleSound = def.cycleSound;
  if (cycleSound && getMag(player, gunId) > 0) {
    system.runTimeout(() => {
      if (player.isValid) sound(player.dimension, cycleSound, player.getHeadLocation(), 0.9);
    }, def.cycleDelay ?? 8);
  }
}

// ------------------------------------------------------------------ firing & reloading

/**
 * @param {Player} player @param {string} gunId @param {GunDef} def @param {number} now
 */
function tryFire(player, gunId, def, now) {
  const st = getState(player);
  if (st.reload || now < st.nextShot) return;
  const mag = getMag(player, gunId);
  if (mag <= 0) {
    st.nextShot = now + 8;
    st.firing = false;
    st.burstUntil = 0;
    if (!startReload(player, gunId, def, now)) sound(player.dimension, "guns.dry_fire", player.getHeadLocation(), 0.8);
    return;
  }
  setMag(player, gunId, mag - 1);
  st.nextShot = now + def.fireDelay;
  st.equipTick = -1000; // hide the controls hint once the player starts shooting
  shoot(player, gunId, def, st);
  if (mag - 1 <= 0) {
    // last round: click, then start reloading on its own if there is ammo
    st.firing = false;
    st.burstUntil = 0;
    st.autoReloadAt = now + Math.max(8, def.fireDelay);
  }
}

/**
 * @param {Player} player @param {string} gunId @param {GunDef} def @param {number} now
 * @returns {boolean} true if a reload is running
 */
function startReload(player, gunId, def, now) {
  const st = getState(player);
  if (st.reload) return true;
  if (getMag(player, gunId) >= def.magazine) {
    notify(player, `§7${def.name} is fully loaded`, 25);
    return false;
  }
  if (!isCreative(player) && countItem(player, def.ammo) <= 0) {
    notify(player, `§cNo ${def.ammoName} rounds! §7Craft them at a Gun Workbench.`);
    return false;
  }
  st.reload = { gunId, start: now, end: now + def.reloadTicks, slot: player.selectedSlotIndex, next: 0 };
  st.firing = false;
  st.burstUntil = 0;
  st.autoReloadAt = -1;
  return true;
}

/** @param {Player} player @param {PlayerState} st @param {number} now */
function updateReload(player, st, now) {
  const r = st.reload;
  if (!r) return;
  const held = heldGun(player);
  if (!held || held.id !== r.gunId || player.selectedSlotIndex !== r.slot) {
    st.reload = undefined;
    notify(player, "§7Reload cancelled", 25);
    return;
  }
  const def = held.def;
  const elapsed = now - r.start;
  while (r.next < def.reloadSounds.length && def.reloadSounds[r.next][0] <= elapsed) {
    sound(player.dimension, def.reloadSounds[r.next][1], player.getHeadLocation(), 0.9);
    r.next++;
  }
  if (now < r.end) return;
  const mag = getMag(player, r.gunId);
  const need = def.magazine - mag;
  const got = isCreative(player) ? need : takeItem(player, def.ammo, need);
  setMag(player, r.gunId, mag + got);
  st.reload = undefined;
  st.counts = scanInventory(player);
}

/** @param {Player} player @param {string} gunId @param {GunDef} def */
function onTrigger(player, gunId, def) {
  const st = getState(player);
  const now = system.currentTick;
  if (st.lastTrigger === now) return; // same click reported by two events
  st.lastTrigger = now;
  if (def.automatic) st.burstUntil = now + def.fireDelay * (def.burst - 1) + 1;
  tryFire(player, gunId, def, now);
}

// ------------------------------------------------------------------ HUD

/** @param {number} value @param {number} max @param {number} width */
function bar(value, max, width) {
  const filled = Math.round((value / max) * width);
  return `§a${"|".repeat(filled)}§8${"|".repeat(Math.max(0, width - filled))}`;
}

/** @param {Player} player @param {PlayerState} st @param {{ id: string, def: GunDef }} held @param {number} now */
function drawHud(player, st, held, now) {
  const { id, def } = held;
  if (now < st.msgUntil) {
    actionBar(player, st.msg);
    return;
  }
  if (now - st.equipTick < 50 && !st.scoped && !st.reload) {
    const scope = def.scope ? " §8• §fHold Sneak§7: scope" : " §8• §fHold Sneak§7: aim";
    actionBar(player, `§f${def.name}  §8• §fUse§7: fire${def.automatic ? " (hold)" : ""} §8• §fDouble-tap Sneak§7: reload${scope}`);
    return;
  }
  const mag = getMag(player, id);
  const reserve = isCreative(player) ? "∞" : String(st.counts?.[def.ammo] ?? 0);
  if (st.reload) {
    const p = (now - st.reload.start) / Math.max(1, st.reload.end - st.reload.start);
    actionBar(player, `§6Reloading ${def.name}  ${bar(p, 1, 20)}  §f${Math.round(p * 100)}%`);
    return;
  }
  const magColor = mag === 0 ? "§c" : mag <= Math.ceil(def.magazine / 4) ? "§6" : "§e";
  const empty = mag === 0 ? (reserve === "0" ? "  §c[NO AMMO]" : "  §c[EMPTY]") : "";
  const scope = st.scoped ? "  §a[SCOPED]" : "";
  actionBar(player, `§f${def.name}  ${magColor}${mag}§7/${def.magazine}  §8|  §7${def.ammoName}: §f${reserve}${empty}${scope}`);
}

// ------------------------------------------------------------------ main loop

system.runInterval(() => {
  const now = system.currentTick;
  for (const player of world.getAllPlayers()) {
    if (!player.isValid) continue;
    const st = getState(player);
    const held = heldGun(player);

    // equip / unequip
    const heldId = held?.id;
    const slot = player.selectedSlotIndex;
    if (heldId !== st.held || slot !== st.heldSlot) {
      st.firing = false;
      st.burstUntil = 0;
      st.autoReloadAt = -1;
      if (held) {
        st.equipTick = now;
        st.nextShot = Math.max(st.nextShot, now + 6);
        sound(player.dimension, held.def.equipSound, player.getHeadLocation(), 0.8);
      }
      st.held = heldId;
      st.heldSlot = slot;
    }

    // crafting / pickup feedback (inventory diff every 5 ticks)
    if (now % 5 === 0) {
      const counts = scanInventory(player);
      if (st.counts) {
        let gun = false;
        let ammo = false;
        for (const [id, n] of Object.entries(counts)) {
          if (n <= (st.counts[id] ?? 0)) continue;
          if (AMMO_ITEMS.has(id)) ammo = true;
          else gun = true;
        }
        if (gun) soundTo(player, "guns.craft.gun");
        else if (ammo) soundTo(player, "guns.craft.ammo", 0.8);
      }
      st.counts = counts;
    }

    // double-tap sneak = reload
    const sneaking = player.isSneaking;
    if (sneaking && !st.sneak) {
      if (held && now - st.lastSneakTap <= DOUBLE_SNEAK_WINDOW) {
        startReload(player, held.id, held.def, now);
        st.lastSneakTap = -100;
      } else {
        st.lastSneakTap = now;
      }
    }
    st.sneak = sneaking;

    // scope
    const wantScope = !!(held && held.def.scope && sneaking && !st.reload);
    if (wantScope !== st.scoped) {
      st.scoped = wantScope;
      soundTo(player, wantScope ? "guns.scope_in" : "guns.scope_out", 0.8);
      if (!wantScope) {
        const fx = player.getEffect("slowness");
        if (fx && fx.amplifier === 6) player.removeEffect("slowness");
      }
    }
    if (st.scoped && now % 4 === 0) {
      // high Slowness narrows the field of view: a cheap, reliable zoom
      player.addEffect("slowness", 10, { amplifier: 6, showParticles: false });
    }

    if (!held) {
      if (st.reload) updateReload(player, st, now);
      continue;
    }

    updateReload(player, st, now);

    if (st.autoReloadAt >= 0 && now >= st.autoReloadAt) {
      st.autoReloadAt = -1;
      if (getMag(player, held.id) === 0 && (isCreative(player) || (st.counts?.[held.def.ammo] ?? 0) > 0)) {
        startReload(player, held.id, held.def, now);
      }
    }

    if (held.def.automatic && (st.firing || now < st.burstUntil)) tryFire(player, held.id, held.def, now);

    if (now % 3 === 0) drawHud(player, st, held, now);
  }

  if (now % 200 === 0) {
    for (const [id, tick] of lastHurt) if (now - tick > 200) lastHurt.delete(id);
  }
}, 1);

// ------------------------------------------------------------------ events

world.afterEvents.itemUse.subscribe((ev) => {
  const def = GUNS[ev.itemStack.typeId];
  if (def) onTrigger(ev.source, ev.itemStack.typeId, def);
});

// Pressing Use while looking at a nearby block is reported as "use on block"
world.afterEvents.itemStartUseOn.subscribe((ev) => {
  const item = ev.itemStack;
  if (!item) return;
  const def = GUNS[item.typeId];
  if (!def || ev.block.typeId === "guns:gun_workbench") return;
  onTrigger(ev.source, item.typeId, def);
});

world.afterEvents.itemStartUse.subscribe((ev) => {
  const def = GUNS[ev.itemStack.typeId];
  if (def && def.automatic) getState(ev.source).firing = true;
});

world.afterEvents.itemStopUse.subscribe((ev) => {
  getState(ev.source).firing = false;
});

world.afterEvents.itemReleaseUse.subscribe((ev) => {
  getState(ev.source).firing = false;
});

world.afterEvents.playerInteractWithBlock.subscribe((ev) => {
  if (ev.block.typeId !== "guns:gun_workbench") return;
  const st = getState(ev.player);
  const now = system.currentTick;
  if (now - st.lastBench < 30) return;
  st.lastBench = now;
  sound(ev.player.dimension, "guns.workbench.use", add(ev.block.location, { x: 0.5, y: 1, z: 0.5 }), 0.9);
});

world.afterEvents.playerLeave.subscribe((ev) => {
  states.delete(ev.playerId);
});
