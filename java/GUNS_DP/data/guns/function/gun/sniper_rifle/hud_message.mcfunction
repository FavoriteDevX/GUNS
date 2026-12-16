execute if score @s guns.msgid matches 1 run return run title @s actionbar [{"text":"No .50 BMG rounds! ","color":"red"},{"text":"Craft them from iron nuggets.","color":"gray"}]
execute if score @s guns.msgid matches 2 run return run title @s actionbar {"text":"Sniper Rifle is fully loaded","color":"gray"}
execute if score @s guns.msgid matches 3 run return run title @s actionbar {"text":"Reload cancelled","color":"gray"}
