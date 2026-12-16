scoreboard players operation @s guns.next = #now guns.data
scoreboard players add @s guns.next 8
scoreboard players set @s guns.burst -1
execute store result score #ok guns.data run function guns:gun/assault_rifle/reload_start
execute if score #ok guns.data matches 0 run playsound guns:dry_fire player @a ~ ~1.5 ~ 0.8 1
