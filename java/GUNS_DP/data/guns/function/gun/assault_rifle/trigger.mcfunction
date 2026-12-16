# a fresh click fires a 3-round burst, holding Use keeps firing
execute if score #gap guns.data matches 2.. run function guns:gun/assault_rifle/start_burst
function guns:gun/assault_rifle/try_fire
