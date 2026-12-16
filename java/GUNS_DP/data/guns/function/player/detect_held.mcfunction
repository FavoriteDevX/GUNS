scoreboard players set #held guns.data 0
execute unless items entity @s weapon.mainhand *[custom_data~{guns:{kind:"gun"}}] run return 0
execute if items entity @s weapon.mainhand *[custom_data~{guns:{id:"assault_rifle"}}] run scoreboard players set #held guns.data 1
execute if items entity @s weapon.mainhand *[custom_data~{guns:{id:"revolver"}}] run scoreboard players set #held guns.data 2
execute if items entity @s weapon.mainhand *[custom_data~{guns:{id:"sniper_rifle"}}] run scoreboard players set #held guns.data 3
