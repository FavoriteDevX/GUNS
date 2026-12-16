scoreboard players add #now guns.data 1
scoreboard players operation #hud guns.data = #now guns.data
scoreboard players operation #hud guns.data %= #c3 guns.data
execute as @a unless score @s guns.init matches 1 run function guns:player/init
execute as @a[gamemode=!spectator] at @s run function guns:player/tick
