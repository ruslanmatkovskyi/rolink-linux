"""Declarative scene operations shared by MCP and future import adapters."""
import math

def require(x):
    if not x:
        raise ValueError("Проверьте параметры операции")


def number(x, lo=-100000, hi=100000):
    return type(x) in (int,float) and math.isfinite(x) and lo <= x <= hi


def validate(actions):
    require(1 <= len(actions) <= 400)
    for a in actions:
        op = a["op"]
        require(isinstance(a["id"],str) and a["id"])
        fields = {"create":{"kind","props"}, "set":{"props"}, "delete":set(),
                  "group":{"members","name"}, "script":{"source"}, "play":set()}
        require(op in fields and set(a) == fields[op] | {"op","id"})
        if op == "create":
            require(a["kind"] in ("Part","Model","Folder","ModuleScript","Script","LocalScript"))
        if op == "group":
            require(isinstance(a["members"], list) and 1 <= len(a["members"]) <= 200
                    and all(isinstance(x,str) for x in a["members"]))
            require(isinstance(a["name"], str) and 0 < len(a["name"]) <= 100)
        if op in ("script","play"):
            require(len(actions)==1)
            if op=="script":
                require(isinstance(a["source"],str) and len(a["source"].encode())<=24000)
            else:
                require(a["id"]=="Workspace")
        if op in ("create","set"):
            require(isinstance(a["props"],dict) and a["props"])
            for k,v in a["props"].items():
                if k in ("Name","Material"):
                    require(isinstance(v,str) and 0<len(v)<=100)
                elif k in ("Position","Orientation","Size","Color","Ambient"):
                    require(isinstance(v,list) and len(v)==3 and all(number(n) for n in v))
                    if k=="Size":
                        require(all(.05<=n<=2048 for n in v))
                    if k in ("Color","Ambient"):
                        require(all(type(n)==int and 0<=n<=255 for n in v))
                elif k=="Anchored":
                    require(type(v)==bool)
                else:
                    limit={"ClockTime":24,"Brightness":10,"Transparency":1}
                    require(k in limit and number(v,0,limit[k]))


def build(kind, origin, count):
    require(len(origin)==3 and all(number(n) for n in origin) and 1<=count<=30)
    actions=[]
    def part(name, offset, size, material="Concrete", color=(205,193,174)):
        props=dict(Name=name,Position=[v+d for v,d in zip(origin,offset)],Size=size,
                   Material=material,Color=list(color),Anchored=True)
        actions.append(dict(op="create",id="Workspace",kind="Part",props=props))
    for i in range(count):
        y,z=i*10,i*16
        if kind=="house":
            part("Floor",(0,y+.25,0),[24,.5,20])
            for x in (-11.75,11.75):
                part("Wall",(x,y+5,0),[.5,10,20])
            part("Back",(0,y+5,9.75),[23,10,.5])
            for x in (-7,7):
                part("Facade",(x,y+5,-9.75),[9.5,10,.5])
            part("Header",(0,y+9,-9.75),[4.5,2,.5])
            if i:
                part("Window",(0,y+4.25,-9.75),[4.5,7.5,.3],"Glass",(117,170,195))
                actions[-1]["props"]["Transparency"]=.42
        elif kind=="road":
            part("Road",(0,.15,z),[16,.3,16],"Asphalt",(55,55,60))
            part("Stripe",(0,.33,z),[.25,.06,8],"SmoothPlastic",(240,220,170))
        elif kind=="rails":
            for x in (-2,2):
                part("Rail",(x,.6,z),[.32,.4,16],"Metal",(100,106,109))
            for j in range(8):
                part("Sleeper",(0,.2,z-7+2*j),[6,.4,.7],"Wood",(97,68,53))
        elif kind=="interior":
            part("Desk",(0,3,z),[6,.3,3],"Wood",(166,118,73))
            for x in (-2.6,2.6):
                for dz in (-1,1):
                    part("Leg",(x,1.425,z+dz),[.3,2.85,.3],"Metal",(55,55,60))
        else:
            raise ValueError("Неизвестный шаблон")
    if kind=="house":
        part("Roof",(0,count*10+.3,0),[25,.6,21],"Slate",(81,86,100))
    validate(actions)
    return actions
