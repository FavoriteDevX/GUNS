// @ts-check
/**
 * Weapon balance sheet for GUNS: Depths of Danger.
 *
 * Damage is in half-hearts (a zombie has 20 health).
 * Times are in game ticks (20 ticks = 1 second).
 * Spread is the radius of the random cone in degrees.
 */

/**
 * @typedef {Object} GunDef
 * @property {string} name            Display name used in the HUD
 * @property {string} ammo            Item id of the ammunition
 * @property {string} ammoName        Short ammo label for the HUD
 * @property {number} magazine        Rounds per magazine / cylinder
 * @property {number} damage          Damage per hit
 * @property {number} headshot        Damage multiplier on headshots
 * @property {number} range           Max distance in blocks
 * @property {number} fireDelay       Ticks between shots
 * @property {boolean} automatic      Keeps firing while the use button is held
 * @property {number} burst           Shots fired per click (automatic guns only)
 * @property {number} spread          Hip-fire spread in degrees
 * @property {number} spreadAim       Spread while sneaking / scoped
 * @property {number} pierce          Extra entities a bullet can pass through
 * @property {number} knockback       Horizontal knockback applied to targets
 * @property {number} recoil          Camera shake intensity
 * @property {number} recoilTime      Camera shake duration (seconds)
 * @property {string} fireSound
 * @property {string} equipSound
 * @property {number} reloadTicks
 * @property {Array<[number, string]>} reloadSounds   [tick, soundId] pairs
 * @property {string} tracer          Particle id drawn along the bullet path
 * @property {number} tracerStep      Blocks between tracer particles
 * @property {number} casingDelay     Ticks until the casing hits the floor (-1 = no casing)
 * @property {string=} cycleSound     Sound played after every shot (bolt action)
 * @property {number=} cycleDelay
 * @property {boolean=} scope         Sneak to zoom
 */

/** @type {Record<string, GunDef>} */
export const GUNS = {
  "guns:assault_rifle": {
    name: "Assault Rifle",
    ammo: "guns:rifle_rounds",
    ammoName: "5.56mm",
    magazine: 30,
    damage: 4,
    headshot: 1.5,
    range: 80,
    fireDelay: 2,
    automatic: true,
    burst: 3,
    spread: 2.6,
    spreadAim: 0.9,
    pierce: 0,
    knockback: 0.08,
    recoil: 0.12,
    recoilTime: 0.08,
    fireSound: "guns.assault_rifle.fire",
    equipSound: "guns.assault_rifle.equip",
    reloadTicks: 46,
    reloadSounds: [
      [2, "guns.assault_rifle.mag_out"],
      [22, "guns.assault_rifle.mag_in"],
      [34, "guns.assault_rifle.charge"],
    ],
    tracer: "guns:bullet_tracer",
    tracerStep: 2,
    casingDelay: 12,
  },
  "guns:revolver": {
    name: "Revolver",
    ammo: "guns:revolver_rounds",
    ammoName: ".357",
    magazine: 6,
    damage: 9,
    headshot: 2,
    range: 64,
    fireDelay: 7,
    automatic: false,
    burst: 1,
    spread: 1.4,
    spreadAim: 0.35,
    pierce: 0,
    knockback: 0.3,
    recoil: 0.35,
    recoilTime: 0.12,
    fireSound: "guns.revolver.fire",
    equipSound: "guns.revolver.cock",
    reloadTicks: 56,
    reloadSounds: [
      [0, "guns.revolver.open"],
      [8, "guns.revolver.eject"],
      [28, "guns.revolver.insert"],
      [42, "guns.revolver.close"],
      [51, "guns.revolver.cock"],
    ],
    tracer: "guns:bullet_tracer",
    tracerStep: 2,
    casingDelay: -1, // a revolver keeps its brass until you reload
  },
  "guns:sniper_rifle": {
    name: "Sniper Rifle",
    ammo: "guns:sniper_rounds",
    ammoName: ".50 BMG",
    magazine: 5,
    damage: 28,
    headshot: 2,
    range: 220,
    fireDelay: 30,
    automatic: false,
    burst: 1,
    spread: 6,
    spreadAim: 0,
    pierce: 2,
    knockback: 0.7,
    recoil: 0.6,
    recoilTime: 0.25,
    fireSound: "guns.sniper.fire",
    equipSound: "guns.sniper.equip",
    reloadTicks: 64,
    reloadSounds: [
      [0, "guns.sniper.bolt_open"],
      [12, "guns.sniper.mag_out"],
      [34, "guns.sniper.mag_in"],
      [52, "guns.sniper.bolt_close"],
    ],
    tracer: "guns:sniper_trail",
    tracerStep: 0.6,
    casingDelay: 22,
    cycleSound: "guns.sniper.bolt",
    cycleDelay: 8,
    scope: true,
  },
};

/** Ticks between two taps of SNEAK that count as a "reload" gesture. */
export const DOUBLE_SNEAK_WINDOW = 8;

/** Bullets shatter glass blocks and panes they hit. */
export const BREAK_GLASS = true;

/** Chance that a bullet hitting a hard block plays a ricochet whine. */
export const RICOCHET_CHANCE = 0.22;

/** Entity types bullets fly through. */
export const IGNORED_ENTITIES = [
  "minecraft:item",
  "minecraft:xp_orb",
  "minecraft:arrow",
  "minecraft:thrown_trident",
  "minecraft:snowball",
  "minecraft:egg",
  "minecraft:ender_pearl",
  "minecraft:fireworks_rocket",
  "minecraft:splash_potion",
  "minecraft:lingering_potion",
  "minecraft:xp_bottle",
  "minecraft:fishing_hook",
  "minecraft:leash_knot",
  "minecraft:painting",
  "minecraft:wind_charge_projectile",
  "minecraft:area_effect_cloud",
];
