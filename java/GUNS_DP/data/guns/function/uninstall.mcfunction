# Removes every score and stops the pack. Disable the pack afterwards with
# /datapack disable "file/GUNS_DP" (or the zip name).
scoreboard objectives remove guns.data
scoreboard objectives remove guns.config
scoreboard objectives remove guns.init
scoreboard objectives remove guns.mag_ar
scoreboard objectives remove guns.mag_rv
scoreboard objectives remove guns.mag_sn
scoreboard objectives remove guns.next
scoreboard objectives remove guns.use
scoreboard objectives remove guns.aim
scoreboard objectives remove guns.burst
scoreboard objectives remove guns.held
scoreboard objectives remove guns.rgun
scoreboard objectives remove guns.rld
scoreboard objectives remove guns.snk
scoreboard objectives remove guns.tap
scoreboard objectives remove guns.msg
scoreboard objectives remove guns.msgid
scoreboard objectives remove guns.eq
scoreboard objectives remove guns.casing
scoreboard objectives remove guns.cyc
scoreboard objectives remove guns.auto
tellraw @s {"text":"GUNS scores removed. Disable the data pack now to finish uninstalling.","color":"yellow"}
