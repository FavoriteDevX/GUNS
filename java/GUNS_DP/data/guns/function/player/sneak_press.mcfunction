scoreboard players operation #d guns.data = #now guns.data
scoreboard players operation #d guns.data -= @s guns.tap
scoreboard players operation @s guns.tap = #now guns.data
# two presses within 8 ticks: reload
execute if score #d guns.data matches ..8 run function guns:player/double_tap
