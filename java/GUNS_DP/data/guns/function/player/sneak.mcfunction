scoreboard players set #snk guns.data 0
execute if predicate guns:sneaking run scoreboard players set #snk guns.data 1
execute if score #snk guns.data matches 1 if score @s guns.snk matches 0 run function guns:player/sneak_press
scoreboard players operation @s guns.snk = #snk guns.data
