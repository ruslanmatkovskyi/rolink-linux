-- Object IDs are local to this edit DataModel. Paths may collide.
local editor = game:GetService("ScriptEditorService")
local lighting = game:GetService("Lighting")
local roots = {Workspace=workspace, Lighting=lighting, ServerScriptService=game:GetService("ServerScriptService"),
    ReplicatedStorage=game:GetService("ReplicatedStorage"), StarterGui=game:GetService("StarterGui"),
    ServerStorage=game:GetService("ServerStorage"), StarterPlayer=game:GetService("StarterPlayer")}
local refs, ids = {}, {}
for k,v in pairs(roots) do refs[k]=v ids[v]=k end
local function identify(obj)
    if not ids[obj] then
        local id = http:GenerateGUID(false)
        ids[obj], refs[id] = id, obj
    end
    return ids[obj]
end
local function resolve(id)
    local obj = assert(refs[id], "Неизвестный ID")
    for _,root in pairs(roots) do
        if obj == root or obj:IsDescendantOf(root) then return obj end
    end
    error("Объект больше не доступен")
end
local function rgb(c)
    return {math.round(c.R*255),math.round(c.G*255),math.round(c.B*255)}
end
local function describe(o)
    local p = {id=identify(o), name=o.Name, class=o.ClassName, parent=identify(o.Parent), children=#o:GetChildren()}
    if o:IsA("BasePart") then
        p.Position,p.Size,p.Color,p.Material = xyz(o.Position),xyz(o.Size),rgb(o.Color),o.Material.Name
        p.Anchored,p.Transparency,p.Orientation = o.Anchored,o.Transparency,xyz(o.Orientation)
    elseif o == lighting then
        p.Brightness,p.ClockTime,p.Ambient = o.Brightness,o.ClockTime,rgb(o.Ambient)
    end
    return p
end
local function browse(cmd)
    local obj = resolve(cmd.root)
    local items = {}
    local children = obj:GetChildren()
    for i=cmd.offset+1,math.min(cmd.offset+100,#children) do table.insert(items,describe(children[i])) end
    local result = {object=describe(obj), items=items, total=#children}
    if cmd.source then
        assert(obj:IsA("LuaSourceContainer"))
        result.source = editor:GetEditorSource(obj)
        assert(#result.source <= 24000, "Скрипт слишком большой")
    end
    return result
end

local function properties(obj, props)
    for k,v in pairs(props) do
        if k=="Size" or k=="Position" or k=="Orientation" then
            assert(obj:IsA("BasePart"))
            obj[k]=Vector3.new(table.unpack(v))
        elseif k=="Color" or k=="Ambient" then
            assert((obj:IsA("BasePart") and k=="Color") or (obj==lighting and k=="Ambient"))
            obj[k]=Color3.fromRGB(table.unpack(v))
        elseif k=="Material" then
            assert(obj:IsA("BasePart"))
            obj.Material=assert(Enum.Material[v])
        elseif k=="Name" and not roots[identify(obj)] then obj.Name=v
        elseif (k=="Transparency" or k=="Anchored") and obj:IsA("BasePart") then obj[k]=v
        elseif (k=="ClockTime" or k=="Brightness") and obj==lighting then obj[k]=v
        else error("Недопустимое свойство "..k) end
    end
end

local function equal(a,b)
    if type(a)~="table" then return a==b end
    if type(b)~="table" then return false end
    for k,v in pairs(a) do if not equal(v,b[k]) then return false end end
    for k in pairs(b) do if a[k]==nil then return false end end
    return true
end
local function edit(cmd)
    for id,expected in pairs(cmd.guard) do
        assert(equal(describe(resolve(id)),expected),"Цель изменилась после предпросмотра")
    end
    local recording = assert(history:TryBeginRecording("RoLinkBatch","RoLinkBatch"))
    local created = {}
    local ok, err = pcall(function()
        for _,a in ipairs(cmd.actions) do
            assert(alive and run:IsEdit() and session == cmd.session)
            local obj = resolve(a.id)
            if a.op=="create" then
                assert(a.kind=="Part" or a.kind=="Model" or a.kind=="Folder" or a.kind=="ModuleScript" or a.kind=="Script" or a.kind=="LocalScript")
                local child=Instance.new(a.kind)
                if child:IsA("BasePart") then child.Anchored=true end
                if child:IsA("BaseScript") then child.Enabled=false end
                properties(child,a.props)
                child.Parent=obj
                table.insert(created,identify(child))
            elseif a.op=="group" then
                local model=Instance.new("Model")
                model.Name=a.name
                model.Parent=obj
                for _,id in ipairs(a.members) do
                    local child=resolve(id)
                    assert(child.Parent==obj and child~=workspace.Terrain and child~=workspace.CurrentCamera)
                    child.Parent=model
                end
                table.insert(created,identify(model))
            elseif a.op=="delete" then
                assert(not roots[a.id] and obj~=workspace.Terrain and obj~=workspace.CurrentCamera)
                obj.Parent=nil
            elseif a.op=="set" then
                properties(obj,a.props)
            elseif a.op=="script" then
                assert(obj:IsA("LuaSourceContainer") and #cmd.actions==1)
                editor:UpdateSourceAsync(obj,function(old)
                    assert(old==a.before and session==cmd.session and run:IsEdit(), "Код уже изменился")
                    return a.source
                end)
            else error("Неизвестная операция") end
        end
    end)
    history:FinishRecording(recording,ok and Enum.FinishRecordingOperation.Commit or Enum.FinishRecordingOperation.Cancel)
    if not ok then error(err) end
    return {committed=true,created=created}
end

local function diagnostics()
    local errors = {}
    for _,entry in ipairs(game:GetService("LogService"):GetLogHistory()) do
        if entry.messageType==Enum.MessageType.MessageError or entry.messageType==Enum.MessageType.MessageWarning then
            table.insert(errors,string.sub(entry.message,1,512))
            if #errors>30 then table.remove(errors,1) end
        end
    end
    return {messages=errors}
end
