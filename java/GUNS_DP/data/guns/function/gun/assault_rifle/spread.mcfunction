scoreboard players set #spr guns.data 260
execute if predicate guns:sneaking run scoreboard players set #spr guns.data 90
execute if predicate guns:unsteady run function guns:shot/unsteady
