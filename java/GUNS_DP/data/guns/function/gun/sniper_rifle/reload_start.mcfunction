execute if score @s guns.rgun matches 1.. run return 1
execute if score @s guns.mag_sn matches 5.. run function guns:hud/notify_full
execute if score @s guns.mag_sn matches 5.. run return 0
execute store result score #have guns.data run clear @s *[custom_data~{guns:{ammo:"sniper"}}] 0
execute unless entity @s[gamemode=creative] if score #have guns.data matches 0 run function guns:hud/notify_no_ammo
execute unless entity @s[gamemode=creative] if score #have guns.data matches 0 run return 0
scoreboard players set @s guns.rgun 3
scoreboard players operation @s guns.rld = #now guns.data
scoreboard players set @s guns.burst -1
scoreboard players set @s guns.auto -1
scoreboard players set @s guns.aim -1
playsound guns:sniper.bolt_open player @a ~ ~1.5 ~ 0.9 1
return 1
