advancement revoke @s only guns:input/use
execute unless score @s guns.init matches 1 run return 0
function guns:player/detect_held
execute if score #held guns.data matches 0 run return 0
scoreboard players operation #gap guns.data = #now guns.data
scoreboard players operation #gap guns.data -= @s guns.use
scoreboard players operation @s guns.use = #now guns.data
# #gap is 1 while Use is held down, 2 or more on a fresh click
execute if score #held guns.data matches 1 run function guns:gun/assault_rifle/trigger
execute if score #held guns.data matches 2 if score #gap guns.data matches 2.. run function guns:gun/revolver/try_fire
execute if score #held guns.data matches 3 if score #gap guns.data matches 2.. run scoreboard players operation @s guns.aim = #now guns.data
