scoreboard players set @s guns.tap -100
execute if score #held guns.data matches 1.. run function guns:reload/start_held
