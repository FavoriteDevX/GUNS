execute if score @s guns.rgun matches 1.. run return 0
execute if score @s guns.next > #now guns.data run return 0
execute if score @s guns.mag_rv matches ..0 run return run function guns:gun/revolver/empty
scoreboard players remove @s guns.mag_rv 1
scoreboard players operation @s guns.next = #now guns.data
scoreboard players add @s guns.next 7
scoreboard players set @s guns.eq -1000
function guns:gun/revolver/shoot
execute if score @s guns.mag_rv matches ..0 run function guns:gun/revolver/last_round
