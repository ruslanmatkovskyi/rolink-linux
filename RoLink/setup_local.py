"""Provision one private test fixture and render a local Studio plugin."""
import argparse
import os
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATE = Path(os.environ.get("ROLINK_STATE", ROOT / ".local"))
PLUGINS = Path(os.environ.get("XDG_DATA_HOME", Path.home()/".local/share")) / "vinegar/prefixes/studio/drive_c/users" / Path.home().name / "AppData/Local/Roblox/Plugins"


def prepare():
    STATE.mkdir(mode=0o700, exist_ok=True)
    for name in ("token", "marker", "proof"):
        path = STATE / name
        if not path.exists():
            with path.open("x") as f:
                path.chmod(0o600)
                f.write(secrets.token_hex(32))
    marker = (STATE / "marker").read_text()
    fixture = STATE / "RoLinkTest.rbxlx"
    if not fixture.exists():
        with fixture.open("x") as f:
            f.write(f'''<roblox version="4">
<External>null</External><External>nil</External>
<Item class="Workspace" referent="RBX0">
<Properties><string name="Name">Workspace</string></Properties>
<Item class="StringValue" referent="RBX1"><Properties>
<string name="Name">RoLinkFixture</string><string name="Value">{marker}</string>
</Properties></Item>
<Item class="SpawnLocation" referent="RBX2"><Properties>
<string name="Name">SpawnLocation</string><bool name="Anchored">true</bool>
<Vector3 name="size"><X>12</X><Y>1</Y><Z>12</Z></Vector3>
<CoordinateFrame name="CFrame"><X>0</X><Y>0.5</Y><Z>0</Z>
<R00>1</R00><R01>0</R01><R02>0</R02><R10>0</R10><R11>1</R11><R12>0</R12><R20>0</R20><R21>0</R21><R22>1</R22></CoordinateFrame>
</Properties></Item>
<Item class="Part" referent="RBX3"><Properties>
<string name="Name">Baseplate</string><bool name="Anchored">true</bool>
<Vector3 name="size"><X>128</X><Y>2</Y><Z>128</Z></Vector3>
<CoordinateFrame name="CFrame"><X>0</X><Y>-1</Y><Z>0</Z>
<R00>1</R00><R01>0</R01><R02>0</R02><R10>0</R10><R11>1</R11><R12>0</R12><R20>0</R20><R21>0</R21><R22>1</R22></CoordinateFrame>
</Properties></Item></Item></roblox>''')
    return fixture


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--install", action="store_true")
    args = parser.parse_args()
    print(prepare())
    if args.install:
        dest = PLUGINS / "RoLink.rbxmx"
        dest.parent.mkdir(parents=True, exist_ok=True)
        code = (ROOT / "plugin.lua").read_text()
        code = code.replace("-- @actions@", (ROOT / "actions.lua").read_text())
        for name in ("token", "marker", "proof"):
            code = code.replace("@" + name + "@", (STATE / name).read_text())
        code = ('<roblox version="4"><Item class="Script" referent="RBX0"><Properties>'
                '<string name="Name">RoLink</string><ProtectedString name="Source"><![CDATA['
                + code + ']]></ProtectedString></Properties></Item></roblox>')
        if dest.exists() and dest.read_text() != code:
            previous = dest.read_text()
            if not previous.startswith('<roblox version="4"><Item class="Script"') or (STATE / "token").read_text() not in previous:
                raise SystemExit("В Plugins уже есть другой RoLink")
            temp = dest.with_suffix(".tmp")
            with temp.open("x") as f:
                temp.chmod(0o600)
                f.write(code)
            temp.replace(dest)
        if dest.exists() and dest.read_text() == code:
            print("Уже установлен", dest)
        else:
            with dest.open("x") as f:
                dest.chmod(0o600)
                f.write(code)
            print(dest)
