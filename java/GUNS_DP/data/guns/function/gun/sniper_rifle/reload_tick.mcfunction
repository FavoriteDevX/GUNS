scoreboard players operation #el guns.data = #now guns.data
scoreboard players operation #el guns.data -= @s guns.rld
execute if score #el guns.data matches 12 run playsound guns:sniper.mag_out player @a ~ ~1.5 ~ 0.9 1
execute if score #el guns.data matches 34 run playsound guns:sniper.mag_in player @a ~ ~1.5 ~ 0.9 1
execute if score #el guns.data matches 52 run playsound guns:sniper.bolt_close player @a ~ ~1.5 ~ 0.9 1
execute if score #el guns.data matches 64.. run function guns:gun/sniper_rifle/reload_finish
