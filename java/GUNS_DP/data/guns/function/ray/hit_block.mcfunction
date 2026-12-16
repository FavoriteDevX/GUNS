execute if score #break_glass guns.config matches 1 if block ~ ~ ~ #guns:shatterable run return run function guns:ray/shatter
scoreboard players set #stop guns.data 1
execute positioned ^ ^ ^-0.25 run function guns:fx/impact
