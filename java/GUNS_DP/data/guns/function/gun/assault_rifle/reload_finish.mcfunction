scoreboard players set @s guns.rgun 0
scoreboard players set #need guns.data 30
scoreboard players operation #need guns.data -= @s guns.mag_ar
execute if entity @s[gamemode=creative] run return run scoreboard players set @s guns.mag_ar 30
execute store result score #have guns.data run clear @s *[custom_data~{guns:{ammo:"rifle"}}] 0
scoreboard players operation #need guns.data < #have guns.data
execute store result storage guns:tmp n int 1 run scoreboard players get #need guns.data
function guns:gun/assault_rifle/take_ammo with storage guns:tmp
scoreboard players operation @s guns.mag_ar += #need guns.data
