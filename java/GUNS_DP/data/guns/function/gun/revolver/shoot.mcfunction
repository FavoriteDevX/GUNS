function guns:gun/revolver/spread
function guns:shot/roll
scoreboard players set #gun guns.data 2
scoreboard players set #base guns.data 900
scoreboard players set #hsm guns.data 200
scoreboard players set #pierce guns.data 0
scoreboard players set #mult guns.data 100
scoreboard players set #steps guns.data 256
scoreboard players set #trc guns.data 5
scoreboard players set #stop guns.data 0
data remove storage guns:shot owner
playsound guns:revolver.fire player @a ~ ~1.5 ~ 6 1
execute anchored eyes positioned ^-0.28 ^-0.2 ^0.9 run function guns:fx/muzzle
tag @s add guns.shooter
function guns:ray/start with storage guns:shot
tag @s remove guns.shooter
tag @e[tag=guns.hit] remove guns.hit
rotate @s ~ ~-2.5
