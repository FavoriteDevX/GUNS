function guns:gun/sniper_rifle/spread
function guns:shot/roll
scoreboard players set #gun guns.data 3
scoreboard players set #base guns.data 2800
scoreboard players set #hsm guns.data 200
scoreboard players set #pierce guns.data 2
scoreboard players set #mult guns.data 100
scoreboard players set #steps guns.data 880
scoreboard players set #trc guns.data 5
scoreboard players set #stop guns.data 0
data remove storage guns:shot owner
playsound guns:sniper.fire player @a ~ ~1.5 ~ 12 1
execute anchored eyes positioned ^-0.28 ^-0.2 ^0.9 run function guns:fx/muzzle
tag @s add guns.shooter
function guns:ray/start with storage guns:shot
tag @s remove guns.shooter
tag @e[tag=guns.hit] remove guns.hit
rotate @s ~ ~-4.0
scoreboard players operation @s guns.casing = #now guns.data
scoreboard players add @s guns.casing 22
scoreboard players operation @s guns.cyc = #now guns.data
scoreboard players add @s guns.cyc 8
