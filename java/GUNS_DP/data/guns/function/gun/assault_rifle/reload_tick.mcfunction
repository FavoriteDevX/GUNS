scoreboard players operation #el guns.data = #now guns.data
scoreboard players operation #el guns.data -= @s guns.rld
execute if score #el guns.data matches 2 run playsound guns:assault_rifle.mag_out player @a ~ ~1.5 ~ 0.9 1
execute if score #el guns.data matches 22 run playsound guns:assault_rifle.mag_in player @a ~ ~1.5 ~ 0.9 1
execute if score #el guns.data matches 34 run playsound guns:assault_rifle.charge player @a ~ ~1.5 ~ 0.9 1
execute if score #el guns.data matches 46.. run function guns:gun/assault_rifle/reload_finish
