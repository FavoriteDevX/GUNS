particle minecraft:smoke ~ ~ ~ 0.04 0.04 0.04 0.01 4
playsound guns:impact neutral @a ~ ~ ~ 2 1
execute if block ^ ^ ^0.25 #minecraft:mineable/pickaxe run return run function guns:fx/impact_hard
particle minecraft:poof ~ ~ ~ 0.05 0.05 0.05 0.02 3
