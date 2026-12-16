execute if score @s guns.rgun matches 1.. unless score @s guns.rgun = #held guns.data run function guns:reload/cancel
scoreboard players operation @s guns.held = #held guns.data
scoreboard players set @s guns.burst -1
scoreboard players set @s guns.auto -1
scoreboard players set @s guns.aim -1
execute if score #held guns.data matches 0 run return run title @s actionbar ""
scoreboard players operation @s guns.eq = #now guns.data
execute if score #held guns.data matches 1 run playsound guns:assault_rifle.equip player @a ~ ~1.5 ~ 0.75 1
execute if score #held guns.data matches 2 run playsound guns:revolver.cock player @a ~ ~1.5 ~ 0.75 1
execute if score #held guns.data matches 3 run playsound guns:sniper.equip player @a ~ ~1.5 ~ 0.75 1
