import bpy,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from vehicle import build_car
c,w=build_car()
assert len(w)==4
for o in c.children:
    print(o.name,len(o.data.vertices),o.data.validate(verbose=True))
