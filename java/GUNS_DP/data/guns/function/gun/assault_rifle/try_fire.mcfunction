execute if score @s guns.rgun matches 1.. run return 0
execute if score @s guns.next > #now guns.data run return 0
execute if score @s guns.mag_ar matches ..0 run return run function guns:gun/assault_rifle/empty
scoreboard players remove @s guns.mag_ar 1
scoreboard players operation @s guns.next = #now guns.data
scoreboard players add @s guns.next 2
scoreboard players set @s guns.eq -1000
function guns:gun/assault_rifle/shoot
execute if score @s guns.mag_ar matches ..0 run function guns:gun/assault_rifle/last_round
