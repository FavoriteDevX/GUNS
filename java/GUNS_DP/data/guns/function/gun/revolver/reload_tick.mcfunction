scoreboard players operation #el guns.data = #now guns.data
scoreboard players operation #el guns.data -= @s guns.rld
execute if score #el guns.data matches 8 run playsound guns:revolver.eject player @a ~ ~1.5 ~ 0.9 1
execute if score #el guns.data matches 28 run playsound guns:revolver.insert player @a ~ ~1.5 ~ 0.9 1
execute if score #el guns.data matches 42 run playsound guns:revolver.close player @a ~ ~1.5 ~ 0.9 1
execute if score #el guns.data matches 51 run playsound guns:revolver.cock player @a ~ ~1.5 ~ 0.9 1
execute if score #el guns.data matches 56.. run function guns:gun/revolver/reload_finish
