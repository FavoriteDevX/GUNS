scoreboard players set #spr guns.data 600
# scoped for at least 8 ticks: dead accurate
execute if score #aimt guns.data matches 8.. run scoreboard players set #spr guns.data 0
execute if predicate guns:unsteady run function guns:shot/unsteady
