function guns:gun/assault_rifle/spread
function guns:shot/roll
scoreboard players set #gun guns.data 1
scoreboard players set #base guns.data 400
scoreboard players set #hsm guns.data 150
scoreboard players set #pierce guns.data 0
scoreboard players set #mult guns.data 100
scoreboard players set #steps guns.data 320
scoreboard players set #trc guns.data 5
scoreboard players set #stop guns.data 0
data remove storage guns:shot owner
playsound guns:assault_rifle.fire player @a ~ ~1.5 ~ 6 1
execute anchored eyes positioned ^-0.28 ^-0.2 ^0.9 run function guns:fx/muzzle
tag @s add guns.shooter
function guns:ray/start with storage guns:shot
tag @s remove guns.shooter
tag @e[tag=guns.hit] remove guns.hit
rotate @s ~ ~-0.4
scoreboard players operation @s guns.casing = #now guns.data
scoreboard players add @s guns.casing 12
