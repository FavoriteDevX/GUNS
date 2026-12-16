execute if score @s guns.msg > #now guns.data run return run function guns:gun/assault_rifle/hud_message
execute if score @s guns.rgun matches 1.. run return run function guns:gun/assault_rifle/hud_reload
scoreboard players operation #t guns.data = #now guns.data
scoreboard players operation #t guns.data -= @s guns.eq
execute if score #t guns.data matches ..50 if score @s guns.aim matches ..-1 run return run title @s actionbar [{"text":"Assault Rifle  ","color":"white"},{"text":"• ","color":"dark_gray"},{"text":"Hold Use: full auto • Sneak: steady aim • Double-tap Sneak: reload","color":"gray"}]
execute store result score #res guns.data run clear @s *[custom_data~{guns:{ammo:"rifle"}}] 0
scoreboard players set #st guns.data 2
execute if score @s guns.mag_ar matches ..8 run scoreboard players set #st guns.data 1
execute if score @s guns.mag_ar matches ..0 run scoreboard players set #st guns.data 0
execute if score #st guns.data matches 0 if score #res guns.data matches 0 unless entity @s[gamemode=creative] run scoreboard players set #st guns.data 3
scoreboard players set #cr guns.data 0
execute if entity @s[gamemode=creative] run scoreboard players set #cr guns.data 1
scoreboard players set #sc guns.data 0
execute if score #st guns.data matches 0 if score #cr guns.data matches 0 run return run title @s actionbar [{"text":"Assault Rifle  ","color":"white"},{"score":{"name":"@s","objective":"guns.mag_ar"},"color":"red"},{"text":"/30","color":"gray"},{"text":"  |  ","color":"dark_gray"},{"text":"5.56mm: ","color":"gray"},{"score":{"name":"#res","objective":"guns.data"},"color":"white"},{"text":"  [EMPTY]","color":"red"}]
execute if score #st guns.data matches 0 if score #cr guns.data matches 1 run return run title @s actionbar [{"text":"Assault Rifle  ","color":"white"},{"score":{"name":"@s","objective":"guns.mag_ar"},"color":"red"},{"text":"/30","color":"gray"},{"text":"  |  ","color":"dark_gray"},{"text":"5.56mm: ","color":"gray"},{"text":"∞","color":"white"},{"text":"  [EMPTY]","color":"red"}]
execute if score #st guns.data matches 1 if score #cr guns.data matches 0 run return run title @s actionbar [{"text":"Assault Rifle  ","color":"white"},{"score":{"name":"@s","objective":"guns.mag_ar"},"color":"gold"},{"text":"/30","color":"gray"},{"text":"  |  ","color":"dark_gray"},{"text":"5.56mm: ","color":"gray"},{"score":{"name":"#res","objective":"guns.data"},"color":"white"}]
execute if score #st guns.data matches 1 if score #cr guns.data matches 1 run return run title @s actionbar [{"text":"Assault Rifle  ","color":"white"},{"score":{"name":"@s","objective":"guns.mag_ar"},"color":"gold"},{"text":"/30","color":"gray"},{"text":"  |  ","color":"dark_gray"},{"text":"5.56mm: ","color":"gray"},{"text":"∞","color":"white"}]
execute if score #st guns.data matches 2 if score #cr guns.data matches 0 run return run title @s actionbar [{"text":"Assault Rifle  ","color":"white"},{"score":{"name":"@s","objective":"guns.mag_ar"},"color":"yellow"},{"text":"/30","color":"gray"},{"text":"  |  ","color":"dark_gray"},{"text":"5.56mm: ","color":"gray"},{"score":{"name":"#res","objective":"guns.data"},"color":"white"}]
execute if score #st guns.data matches 2 if score #cr guns.data matches 1 run return run title @s actionbar [{"text":"Assault Rifle  ","color":"white"},{"score":{"name":"@s","objective":"guns.mag_ar"},"color":"yellow"},{"text":"/30","color":"gray"},{"text":"  |  ","color":"dark_gray"},{"text":"5.56mm: ","color":"gray"},{"text":"∞","color":"white"}]
execute if score #st guns.data matches 3 if score #cr guns.data matches 0 run return run title @s actionbar [{"text":"Assault Rifle  ","color":"white"},{"score":{"name":"@s","objective":"guns.mag_ar"},"color":"red"},{"text":"/30","color":"gray"},{"text":"  |  ","color":"dark_gray"},{"text":"5.56mm: ","color":"gray"},{"score":{"name":"#res","objective":"guns.data"},"color":"white"},{"text":"  [NO AMMO]","color":"red"}]
