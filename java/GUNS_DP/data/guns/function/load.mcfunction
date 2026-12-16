# GUNS: Depths of Danger (Java Edition)
scoreboard objectives add guns.data dummy
scoreboard objectives add guns.config dummy
scoreboard objectives add guns.init dummy
scoreboard objectives add guns.mag_ar dummy
scoreboard objectives add guns.mag_rv dummy
scoreboard objectives add guns.mag_sn dummy
scoreboard objectives add guns.next dummy
scoreboard objectives add guns.use dummy
scoreboard objectives add guns.aim dummy
scoreboard objectives add guns.burst dummy
scoreboard objectives add guns.held dummy
scoreboard objectives add guns.rgun dummy
scoreboard objectives add guns.rld dummy
scoreboard objectives add guns.snk dummy
scoreboard objectives add guns.tap dummy
scoreboard objectives add guns.msg dummy
scoreboard objectives add guns.msgid dummy
scoreboard objectives add guns.eq dummy
scoreboard objectives add guns.casing dummy
scoreboard objectives add guns.cyc dummy
scoreboard objectives add guns.auto dummy
execute unless score #now guns.data matches -2147483648.. run scoreboard players set #now guns.data 0
# set to 0 to stop bullets from breaking glass
execute unless score #break_glass guns.config matches 0..1 run scoreboard players set #break_glass guns.config 1
scoreboard players set #c3 guns.data 3
scoreboard players set #c10 guns.data 10
scoreboard players set #c16 guns.data 16
scoreboard players set #c20 guns.data 20
scoreboard players set #c70 guns.data 70
scoreboard players set #c85 guns.data 85
scoreboard players set #c100 guns.data 100
scoreboard players set #c1000 guns.data 1000
