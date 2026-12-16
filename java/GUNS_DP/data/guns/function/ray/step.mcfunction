# entities whose hitbox contains this point
execute positioned ~-0.99 ~-0.99 ~-0.99 as @e[dx=0,dy=0,dz=0,tag=!guns.shooter,tag=!guns.hit,type=!#guns:bullet_ignores] positioned ~0.98 ~0.98 ~0.98 if entity @s[dx=0,dy=0,dz=0] positioned ~0.01 ~0.01 ~0.01 run function guns:ray/hit_entity
execute if score #stop guns.data matches 1 run return 0
execute unless block ~ ~ ~ #guns:bullet_passable run function guns:ray/hit_block
execute if score #stop guns.data matches 1 run return 0
scoreboard players remove #trc guns.data 1
execute if score #trc guns.data matches ..0 run function guns:ray/tracer
scoreboard players remove #steps guns.data 1
execute if score #steps guns.data matches 1.. positioned ^ ^ ^0.25 run function guns:ray/step
