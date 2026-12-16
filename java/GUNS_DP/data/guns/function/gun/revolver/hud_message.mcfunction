execute if score @s guns.msgid matches 1 run return run title @s actionbar [{"text":"No .357 rounds! ","color":"red"},{"text":"Craft them from iron nuggets.","color":"gray"}]
execute if score @s guns.msgid matches 2 run return run title @s actionbar {"text":"Revolver is fully loaded","color":"gray"}
execute if score @s guns.msgid matches 3 run return run title @s actionbar {"text":"Reload cancelled","color":"gray"}
