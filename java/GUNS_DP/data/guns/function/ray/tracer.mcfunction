execute if score #gun guns.data matches 3 run particle minecraft:dust{color:[0.80,0.92,1.0],scale:0.7} ~ ~ ~ 0 0 0 0 1 force @a
execute if score #gun guns.data matches 3 run return run scoreboard players set #trc guns.data 3
particle minecraft:dust{color:[1.0,0.83,0.45],scale:0.5} ~ ~ ~ 0 0 0 0 1 force @a
scoreboard players set #trc guns.data 8
