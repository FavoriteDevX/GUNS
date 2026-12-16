# fires when the scope comes down (Use released)
scoreboard players operation #d guns.data = #now guns.data
scoreboard players operation #d guns.data -= @s guns.use
execute if score #d guns.data matches ..1 run return 0
scoreboard players operation #aimt guns.data = @s guns.use
scoreboard players operation #aimt guns.data -= @s guns.aim
scoreboard players set @s guns.aim -1
function guns:gun/sniper_rifle/try_fire
