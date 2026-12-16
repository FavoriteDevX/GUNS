# random point inside a circle of radius #spr (hundredths of a degree)
execute store result score #rx guns.data run random value -1000..1000
execute store result score #ry guns.data run random value -1000..1000
scoreboard players operation #rr guns.data = #rx guns.data
scoreboard players operation #rr guns.data *= #rx guns.data
scoreboard players operation #t guns.data = #ry guns.data
scoreboard players operation #t guns.data *= #ry guns.data
scoreboard players operation #rr guns.data += #t guns.data
execute if score #rr guns.data matches 1000001.. run return run function guns:shot/roll
scoreboard players operation #rx guns.data *= #spr guns.data
scoreboard players operation #rx guns.data /= #c1000 guns.data
scoreboard players operation #ry guns.data *= #spr guns.data
scoreboard players operation #ry guns.data /= #c1000 guns.data
execute store result storage guns:shot yaw double 0.01 run scoreboard players get #rx guns.data
execute store result storage guns:shot pitch double 0.01 run scoreboard players get #ry guns.data
