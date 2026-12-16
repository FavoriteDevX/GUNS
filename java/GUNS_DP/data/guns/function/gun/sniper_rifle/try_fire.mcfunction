execute if score @s guns.rgun matches 1.. run return 0
execute if score @s guns.next > #now guns.data run return 0
execute if score @s guns.mag_sn matches ..0 run return run function guns:gun/sniper_rifle/empty
scoreboard players remove @s guns.mag_sn 1
scoreboard players operation @s guns.next = #now guns.data
scoreboard players add @s guns.next 30
scoreboard players set @s guns.eq -1000
function guns:gun/sniper_rifle/shoot
execute if score @s guns.mag_sn matches ..0 run function guns:gun/sniper_rifle/last_round
