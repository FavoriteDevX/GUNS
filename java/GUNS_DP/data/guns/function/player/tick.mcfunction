function guns:player/detect_held
execute unless score @s guns.held = #held guns.data run function guns:player/equip_changed
execute if score @s guns.casing = #now guns.data run playsound guns:casing player @a ~ ~ ~ 0.7 1
execute if score @s guns.cyc = #now guns.data run playsound guns:sniper.bolt player @a ~ ~1.5 ~ 1 1
function guns:player/sneak
execute if score #held guns.data matches 0 run return 0
execute if score @s guns.rgun matches 1 run function guns:gun/assault_rifle/reload_tick
execute if score @s guns.rgun matches 2 run function guns:gun/revolver/reload_tick
execute if score @s guns.rgun matches 3 run function guns:gun/sniper_rifle/reload_tick
execute if score @s guns.auto = #now guns.data run function guns:reload/start_held
execute if score #held guns.data matches 1 if score @s guns.burst >= #now guns.data run function guns:gun/assault_rifle/try_fire
execute if score #held guns.data matches 3 if score @s guns.aim matches 0.. run function guns:gun/sniper_rifle/check_release
execute if score #hud guns.data matches 0 run function guns:hud/tick
