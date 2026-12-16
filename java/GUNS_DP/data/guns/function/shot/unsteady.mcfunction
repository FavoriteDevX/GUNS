# moving or airborne: wider spread
execute if score #spr guns.data matches ..49 run scoreboard players set #spr guns.data 50
scoreboard players operation #spr guns.data *= #c16 guns.data
scoreboard players operation #spr guns.data /= #c10 guns.data
