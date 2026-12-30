-- RoLink test bridge. No script evaluation or general-purpose mutation.
local http = game:GetService("HttpService")
local history = game:GetService("ChangeHistoryService")
local run = game:GetService("RunService")
local token, marker = "@token@", "@marker@"
local name = "RoLinkRedProof"
print("[RoLink] loaded", game.Name, game.PlaceId, game.GameId, run:IsEdit(), workspace:FindFirstChild("RoLinkFixture") ~= nil)
local alive = true
local session = http:GenerateGUID(false)
local seen = {}
local undoCount = 0
local listener = history.OnUndo:Connect(function()
    undoCount = undoCount + 1
end)
plugin.Unloading:Connect(function()
    alive = false
    listener:Disconnect()
end)

local function fixture()
    local tag = workspace:FindFirstChild("RoLinkFixture")
    return tag ~= nil and tag:IsA("StringValue") and tag.Value == marker
        and game.PlaceId == 0 and game.GameId == 0
end

local function xyz(v)
    return {v.X, v.Y, v.Z}
end

local function scan()
    local objects, spawn, matches, part = {}, nil, 0, nil
    local items = workspace:GetDescendants()
    assert(#items <= 250, "Workspace слишком большой для теста")
    for _, obj in ipairs(items) do
        table.insert(objects, {name=obj.Name, class=obj.ClassName, path=obj:GetFullName()})
        if obj:IsA("SpawnLocation") then
            assert(not spawn, "Больше одного SpawnLocation")
            spawn = obj
        end
        if obj.Name == name then
            matches = matches + 1
            if obj.ClassName == "Part" and obj.Parent == workspace then
                part = {name=obj.Name, position=xyz(obj.Position), size=xyz(obj.Size),
                    red=obj.Color == Color3.new(1,0,0), anchored=obj.Anchored}
            end
        end
    end
    local can, label = history:GetCanUndo()
    return {objects=objects, spawn=spawn and xyz(spawn.Position), count=matches,
        part=part, canUndo=can, undoLabel=tostring(label), undos=undoCount,
        fixture=fixture()}, spawn
end

-- @actions@
local enabled = false
local function execute(cmd, target)
    assert(alive and run:IsEdit() and session == cmd.session and target == game.Name)
    assert(DateTime.now().UnixTimestampMillis < cmd.expires)
    assert(not seen[cmd.id], "Повтор команды")
    seen[cmd.id] = true
    assert(fixture() or enabled)
    if cmd.op=="browse" then return browse(cmd) end
    if cmd.op=="errors" then return diagnostics() end
    if cmd.op=="batch" then return edit(cmd) end
    if cmd.op=="play" then
        task.delay(1.5,function()
            if session==cmd.session and alive and run:IsEdit() and (fixture() or enabled) then
                local ok,err=pcall(function() game:GetService("StudioTestService"):ExecutePlayModeAsync({}) end)
                if not ok then warn("[RoLink]",err) end
            end
        end)
        return {scheduled=true}
    end
    local data, spawn = scan()
    if cmd.op == "read" then return data end
    assert(cmd.op == "red" and fixture() and data.count == 0 and spawn)
    local position = spawn.Position + Vector3.new(10, 0.5, 0)
    assert(position == Vector3.new(table.unpack(cmd.position)), "Спавн перемещён")
    local recording = assert(history:TryBeginRecording(name, name), "История занята")
    local obj
    local ok, err = pcall(function()
        obj = Instance.new("Part")
        obj.Name = name
        obj.Anchored = true
        obj.Size = Vector3.new(4,2,4)
        obj.Color = Color3.new(1,0,0)
        obj.Position = position
        obj.Parent = workspace
    end)
    if not ok then
        if obj then obj:Destroy() end
        history:FinishRecording(recording, Enum.FinishRecordingOperation.Cancel)
        error(err)
    end
    history:FinishRecording(recording, Enum.FinishRecordingOperation.Commit)
    return {committed=true}
end

local function exchange(body)
    local response = http:RequestAsync({
        Url="http://localhost:38741/poll", Method="POST",
        Headers={["Content-Type"]="application/json", ["X-RoLink"]=token},
        Body=http:JSONEncode(body),
    })
    assert(response.Success, "HTTP " .. tostring(response.StatusCode))
    local reply = http:JSONDecode(response.Body)
    assert(reply.proof == "@proof@", "Сервер RoLink не подтверждён")
    return reply
end

local function rotate()
    session = http:GenerateGUID(false)
    seen = {}
end
local button=plugin:CreateToolbar("RoLink"):CreateButton("RoLink","Разрешить доступ к текущему проекту до закрытия", "", "RoLink")
button.Click:Connect(function()
    enabled=not enabled
    button:SetActive(enabled)
    rotate()
end)
game:GetPropertyChangedSignal("Name"):Connect(rotate)
game:GetPropertyChangedSignal("PlaceId"):Connect(rotate)
run:GetPropertyChangedSignal("RunState"):Connect(rotate)

task.spawn(function()
    local result, connected, reported = nil, false, false
    while alive do
        if run:IsEdit() and (fixture() or enabled) then
            local target = game.Name
            local sid = session
            local ok, cmd = pcall(exchange, {session=sid, title=target, result=result})
            result = nil
            if not ok then
                if not reported then warn("[RoLink] HTTP", tostring(cmd)) end
                reported = true
                if connected then rotate() end
                connected = false
                task.wait(2)
            elseif sid == session then
                if not connected then print("[RoLink] Подключён", target, sid) end
                connected = true
                if cmd.id then
                    local success, value = pcall(execute, cmd, target)
                    result = {id=cmd.id, ok=success, value=success and value or tostring(value)}
                end
            end
        elseif connected then
            rotate()
            connected, result = false, nil
        end
        task.wait(result and 0.05 or 0.6)
    end
end)
