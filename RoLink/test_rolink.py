import time
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
import pytest
import server as s


@pytest.fixture
def b(monkeypatch):
    bridge = s.Bridge(timeout=0.35)
    monkeypatch.setattr(s, "bridge", bridge)
    bridge.poll("a", "Test")
    return bridge


def delivery(b):
    for _ in range(100):
        cmd = b.poll("a","Test")
        if cmd:
            return cmd
        time.sleep(.002)
    pytest.fail("no command")


def reply(b, cmd, value):
    b.poll("a","Test",dict(id=cmd["id"],ok=True,value=value))


def test_flow(b):
    clean = dict(fixture=True,count=0,spawn=[0,.5,0])
    with ThreadPoolExecutor() as pool:
        f = pool.submit(s.preview_red,"a")
        reply(b,delivery(b),clean)
        plan = f.result()
        assert plan["position"] == [10,1,0]
        with pytest.raises(ValueError):
            s.apply_red(plan["plan"],False)
        f = pool.submit(s.apply_red,plan["plan"],True)
        cmd = delivery(b)
        assert cmd["op"] == "read"
        reply(b,cmd,clean)
        cmd = delivery(b)
        assert cmd["op"] == "red" and cmd["position"] == plan["position"]
        assert b.poll("a","Test") == {}
        reply(b,cmd,{"committed":True})
        assert f.result()["committed"]
        with pytest.raises(ValueError):
            s.apply_red(plan["plan"],True)
        for n in (1,2,0):
            f = pool.submit(s.verify_red,"a",plan["position"])
            cmd = delivery(b)
            assert cmd["op"] == "read"
            reply(b,cmd,dict(count=n,part=dict(name=s.NAME,position=[10,1,0],
                size=[4,2,4],red=True,anchored=True)))
            assert f.result()["verified"] == (n == 1)


@pytest.mark.parametrize("change", [dict(fixture=False),dict(count=1),dict(spawn=None)])
def test_unsafe(change):
    with pytest.raises(ValueError):
        s.target(dict(fixture=True,count=0,spawn=[0,0,0]) | change)


def test_disconnect_before_write(b):
    b.plans["p"] = "a",time.monotonic()+5,[10,1,0]
    with ThreadPoolExecutor() as pool:
        f = pool.submit(s.apply_red,"p",True)
        assert delivery(b)["op"] == "read"
        assert b.poll("new","Test") == {}
        with pytest.raises(TimeoutError):
            f.result()
        assert not b.poll("a","Test")


def test_lost_ack(b):
    with ThreadPoolExecutor() as pool:
        f = pool.submit(b.call,"a","red")
        cmd = delivery(b)
        with pytest.raises(TimeoutError,match="неизвестен"):
            f.result()
        assert not b.poll("a","Test")
        reply(b,cmd,{"committed":True})
        assert not b.pending


def test_restart(b):
    b.plans["p"] = "a",time.monotonic()+5,[10,1,0]
    b.live["a"] = "Test",time.monotonic()-10
    b.poll("b","Test")
    assert s.projects() == [{"session":"b","title":"Test"}]
    b.poll("a","Test")
    with pytest.raises(ValueError):
        s.apply_red("p",True)


def test_multiple(b):
    with ThreadPoolExecutor() as pool:
        f = pool.submit(b.call,"a")
        assert b.poll("b","Test") == {}
        cmd = delivery(b)
        reply(b,cmd,dict(test=True))
        assert f.result()["test"]
        assert len(s.projects()) == 2
        with pytest.raises(ValueError):
            b.poll("a","Other")


def test_http(b):
    with s.serve("private",0) as port:
        for token,expected in [("wrong",403),("private",200)]:
            c = HTTPConnection("127.0.0.1",port,timeout=2)
            c.request("POST","/poll",'{"session":"b","title":"Test"}',{"X-RoLink":token})
            assert c.getresponse().status == expected
            c.close()


@pytest.mark.parametrize("kind,n", [("house",40),("rails",50),("road",10),("interior",25)])
def test_templates(kind,n):
    entries=s.scene.build(kind,[24,0,0],5)
    assert len(entries)==n
    assert all(a["props"]["Anchored"] for a in entries)


@pytest.mark.parametrize("props", [{"Source":"bad"},{"Size":[0,1,1]},{"Position":[1,2,float("nan")]},
                                   {"Position":[False,1,1]},{"Color":[256,0,0]},{"Transparency":2}])
def test_invalid_props(props):
    with pytest.raises(ValueError):
        s.scene.validate([dict(op="set",id="x",props=props)])


def test_script_preview(monkeypatch,b):
    monkeypatch.setattr(s,"browse",lambda *args,**kwargs:dict(source="old\n",object={"id":"x"}))
    plan=s.preview_batch("a",[dict(op="script",id="x",source="new\n")])
    assert "-old\n+new" in plan["diff"]
    with pytest.raises(ValueError):
        s.apply_red(plan["plan"], True)
    with pytest.raises(ValueError):
        s.apply_batch(plan["plan"], False)
    with ThreadPoolExecutor() as pool:
        f=pool.submit(s.apply_batch,plan["plan"],True)
        cmd=delivery(b)
        assert cmd["guard"]["x"]=={"id":"x"}
        assert cmd["actions"][0]["before"]=="old\n"
        reply(b,cmd,{"committed":True})
        assert f.result()["committed"]
    with pytest.raises(ValueError):
        s.apply_batch(plan["plan"],True)


def test_expired_before_delivery(b):
    with ThreadPoolExecutor() as pool:
        f=pool.submit(b.call,"a","red")
        with pytest.raises(TimeoutError):
            f.result()
        assert b.poll("a","Test")=={}


def test_spawn_moved(b):
    b.plans["p"]="a",time.monotonic()+60,[10,1,0]
    with ThreadPoolExecutor() as pool:
        f=pool.submit(s.apply_red,"p",True)
        reply(b,delivery(b),dict(fixture=True,count=0,spawn=[1,.5,0]))
        with pytest.raises(ValueError):
            f.result()
        assert not b.pending


def test_host_and_auth(b):
    import json
    with s.serve("private",0,proof="reply-proof") as port:
        for host,expected in [("localhost",200),("other.invalid",403)]:
            c=HTTPConnection("127.0.0.1",port,timeout=2)
            c.request("POST","/poll",'{"session":"b","title":"Test"}',
                      {"X-RoLink":"private","Host":f"{host}:{port}"})
            response=c.getresponse()
            assert response.status==expected
            if expected==200:
                assert json.loads(response.read())["proof"]=="reply-proof"
            c.close()
