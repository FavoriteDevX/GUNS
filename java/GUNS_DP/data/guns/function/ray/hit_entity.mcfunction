# runs as the entity that was hit, at the hit point
execute if score #stop guns.data matches 1 run return 0
tag @s add guns.hit
execute if entity @s[type=player,gamemode=creative] run return 0
execute if entity @s[type=player,gamemode=spectator] run return 0
execute if entity @s[type=#guns:tameable] if function guns:ray/check_pet run return 0
# headshot: the hit point is at most 0.28 blocks below the eyes
execute summon minecraft:marker run function guns:ray/marker_y
scoreboard players operation #hy guns.data = #my guns.data
execute at @s anchored eyes positioned ^ ^ ^ summon minecraft:marker run function guns:ray/marker_y
scoreboard players remove #my guns.data 280
scoreboard players set #hs guns.data 0
execute if score #hy guns.data >= #my guns.data run scoreboard players set #hs guns.data 1
scoreboard players operation #dmg guns.data = #base guns.data
scoreboard players operation #dmg guns.data *= #mult guns.data
scoreboard players operation #dmg guns.data /= #c100 guns.data
execute if score #hs guns.data matches 1 run scoreboard players operation #dmg guns.data *= #hsm guns.data
execute if score #hs guns.data matches 1 run scoreboard players operation #dmg guns.data /= #c100 guns.data
execute store result storage guns:shot dmg double 0.01 run scoreboard players get #dmg guns.data
function guns:ray/damage with storage guns:shot
particle minecraft:crit ~ ~ ~ 0.1 0.1 0.1 0.2 6
execute if score #hs guns.data matches 1 run particle minecraft:damage_indicator ~ ~ ~ 0.1 0.1 0.1 0.1 3
execute if score #hs guns.data matches 0 as @e[type=player,tag=guns.shooter,limit=1] at @s run playsound guns:hit ui @s ~ ~ ~ 0.8 1
execute if score #hs guns.data matches 1 as @e[type=player,tag=guns.shooter,limit=1] at @s run playsound guns:headshot ui @s ~ ~ ~ 1 1
# pierce: next target takes 70% damage
execute if score #pierce guns.data matches ..0 run scoreboard players set #stop guns.data 1
scoreboard players remove #pierce guns.data 1
scoreboard players operation #mult guns.data *= #c70 guns.data
scoreboard players operation #mult guns.data /= #c100 guns.data
