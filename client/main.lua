-- abg_safehouse client: shows what the server decided. It never decides anything itself and never knows the code.
-- Moving parts are local objects created when the player is near the house:
--   bed, secret door, key panel (+ one small object per key, attached to the panel), bedside lamp (off / on model).
-- The amber display in the wall and the screens in the secret room are one live web page drawn onto a texture (DUI).

local STATE_KEY = 'abg_safehouse'
local L = ABG_LAYOUT
local SPAWN_DIST, DESPAWN_DIST = 80.0, 110.0
local RES = GetCurrentResourceName()

local function ease(t)            -- smooth start and stop
    t = math.max(0.0, math.min(1.0, t))
    return t * t * (3.0 - 2.0 * t)
end

-- each part: t = how far along it is now (0 closed .. 1 open), pose(t) -> local position, pitch
local parts = {
    bed = {
        def = L.bed, t = 0.0,
        pose = function(t) return L.bed.closed + L.bed.slide * ease(t), 0.0 end,
    },
    door = {
        def = L.door, t = 0.0,
        -- three steps: 1) sink straight back, 2) short hold, 3) slide sideways behind the wall
        pose = function(t)
            local back = ease(t / 0.25)
            local side = ease((t - 0.40) / 0.60)
            return L.door.closed + L.door.recess * back + L.door.slide * side, 0.0
        end,
    },
    panel = {
        def = L.panel, t = 0.0,
        pose = function(t) return L.panel.hinge, -90.0 * ease(t) end,   -- flips down into a keyboard shelf
    },
}

local target = { bed = false, panel = false, door = false }
local spawned, spawning = false, false
local interior = 0
local zones = {}
local lampObj, lampOn = nil, nil
local keys = {}                   -- [id] = { obj, def }
local keyOrder = {}
local dui, duiTxd = nil, nil

local keypad = { open = false, cam = nil, text = '', lockedUntil = 0, busy = false }

local function wanted(name) return target[name] and 1.0 or 0.0 end

-- ---------------------------------------------------------------- sound (played by the hidden NUI page)
local function playSound(name, localPos, range, gain)
    local ped = PlayerPedId()
    local me = ABG_Local(GetEntityCoords(ped))
    local d = #(me - localPos)
    range = range or Config.SoundRange
    if d > range then return end
    local v = (1.0 - d / range) ^ 1.6
    if math.abs(me.z - localPos.z) > 2.0 then v = v * 0.35 end      -- other floor: through the slab
    v = v * (gain or 1.0) * Config.SoundVolume
    if v > 0.01 then SendNUIMessage({ action = 'sound', name = name, volume = math.min(1.0, v) }) end
end

-- ---------------------------------------------------------------- objects
local function loadModel(model)
    if not IsModelInCdimage(model) then return false end
    RequestModel(model)
    local t0 = GetGameTimer()
    while not HasModelLoaded(model) do
        if GetGameTimer() - t0 > 8000 then return false end
        Wait(20)
    end
    return true
end

local function makeObject(model, localPos, room)
    local w = ABG_World(localPos)
    local obj = CreateObjectNoOffset(model, w.x, w.y, w.z, false, false, false)
    SetEntityAsMissionEntity(obj, true, true)
    FreezeEntityPosition(obj, true)
    SetEntityInvincible(obj, true)
    SetEntityCanBeDamaged(obj, false)
    SetEntityRotation(obj, 0.0, 0.0, L.heading, 2, true)
    if interior ~= 0 and room then ForceRoomForEntity(obj, interior, room) end
    return obj
end

local function removeObject(obj)
    if obj and DoesEntityExist(obj) then
        SetEntityAsMissionEntity(obj, true, true)
        DeleteObject(obj)
    end
end

local function applyPose(p)
    if not p.obj or not DoesEntityExist(p.obj) then return end
    local pos, pitch = p.pose(p.t)
    local w = ABG_World(pos)
    SetEntityCoordsNoOffset(p.obj, w.x, w.y, w.z, false, false, false)
    SetEntityRotation(p.obj, pitch, 0.0, L.heading, 2, true)
end

local function setLamp(on)
    if lampOn == on and lampObj and DoesEntityExist(lampObj) then return end
    removeObject(lampObj)
    lampObj = makeObject(on and L.lamp.on or L.lamp.off, L.lamp.pos, L.lamp.room)
    lampOn = on
end

local function attachKey(k, pressed)
    -- the key stands on the panel's inner face; pressed = pushed 4 mm into the plate
    AttachEntityToEntity(k.obj, parts.panel.obj, 0, k.def.x, -L.panel.thick + (pressed and 0.004 or 0.0), k.def.z,
        0.0, 0.0, 0.0, false, false, false, false, 2, true)
end

-- ---------------------------------------------------------------- live screens (DUI)
local function duiSend(msg)
    if dui then SendDuiMessage(dui, json.encode(msg)) end
end

local function startDui()
    if dui then return end
    dui = CreateDui(('https://cfx-nui-%s/html/dui.html'):format(RES), 1024, 1024)
    CreateThread(function()
        local t0 = GetGameTimer()
        while dui and not IsDuiAvailable(dui) and GetGameTimer() - t0 < 8000 do Wait(50) end
        if not dui then return end
        RequestStreamedTextureDict(L.dui.txd, false)
        t0 = GetGameTimer()
        while not HasStreamedTextureDictLoaded(L.dui.txd) and GetGameTimer() - t0 < 5000 do Wait(50) end
        if not dui then return end
        duiTxd = duiTxd or CreateRuntimeTxd('abg_safehouse_rt')
        CreateRuntimeTextureFromDuiHandle(duiTxd, 'screens', GetDuiHandle(dui))
        AddReplaceTexture(L.dui.txd, L.dui.txn, 'abg_safehouse_rt', 'screens')
        Wait(300)
        duiSend({ type = 'display', mode = target.panel and 'ready' or 'idle' })
    end)
end

local function stopDui()
    if not dui then return end
    RemoveReplaceTexture(L.dui.txd, L.dui.txn)
    SetStreamedTextureDictAsNoLongerNeeded(L.dui.txd)
    DestroyDui(dui)
    dui = nil
end

-- ---------------------------------------------------------------- spawn / despawn
local function despawn()
    for _, k in pairs(keys) do removeObject(k.obj) end
    keys, keyOrder = {}, {}
    for _, p in pairs(parts) do
        removeObject(p.obj)
        p.obj = nil
    end
    removeObject(lampObj)
    lampObj, lampOn = nil, nil
    stopDui()
    spawned = false
end

local function spawn()
    if spawning then return end
    spawning = true
    local models = { L.lamp.off, L.lamp.on }
    for _, p in pairs(parts) do models[#models + 1] = p.def.model end
    for _, k in ipairs(L.keys) do models[#models + 1] = k.model end
    for _, m in ipairs(models) do
        if not loadModel(m) then
            spawning = false
            return
        end
    end
    interior = GetInteriorAtCoords(L.origin.x, L.origin.y, L.origin.z + 1.0)
    for name, p in pairs(parts) do
        p.t = wanted(name)                       -- late joiners see the current state at once, no replay
        p.obj = makeObject(p.def.model, (p.pose(p.t)), p.def.room)
        applyPose(p)
    end
    for _, def in ipairs(L.keys) do
        local k = { def = def, obj = makeObject(def.model, L.panel.hinge, L.panel.room) }
        SetEntityCollision(k.obj, false, false)
        keys[def.id] = k
        keyOrder[#keyOrder + 1] = k
        attachKey(k, false)
    end
    setLamp(target.bed)
    for _, m in ipairs(models) do SetModelAsNoLongerNeeded(m) end
    startDui()
    spawned, spawning = true, false
end

-- ---------------------------------------------------------------- state from the server
local function setState(v)
    if type(v) ~= 'table' then return end
    local old = { bed = target.bed, panel = target.panel, door = target.door }
    target.bed, target.panel, target.door = v.bed == true, v.panel == true, v.door == true
    if not spawned then return end
    if target.bed ~= old.bed then
        setLamp(target.bed)                      -- lamp on = bed open; lamp off = bed closed
        playSound(target.bed and 'lamp_on' or 'lamp_off', L.lamp.pos, 12.0)
        local name = target.bed and 'bed_open' or 'bed_close'
        SetTimeout(120, function() playSound(name, L.bed.closed) end)
    end
    if target.door ~= old.door then
        playSound(target.door and 'door_open' or 'door_close', L.door.closed)
    end
    if target.panel ~= old.panel then
        playSound(target.panel and 'panel_open' or 'panel_close', L.panel.hinge, 14.0)
        if not keypad.open then duiSend({ type = 'display', mode = target.panel and 'ready' or 'idle' }) end
    end
end

AddStateBagChangeHandler(STATE_KEY, 'global', function(_, _, value) setState(value) end)
setState(GlobalState[STATE_KEY])

CreateThread(function()
    while true do
        local d = #(GetEntityCoords(PlayerPedId()) - L.origin)
        if not spawned and d < SPAWN_DIST then
            spawn()
        elseif spawned and d > DESPAWN_DIST then
            despawn()
        end
        local moving = false
        if spawned then
            local dt = GetFrameTime()
            for name, p in pairs(parts) do
                local goal = wanted(name)
                if p.t ~= goal then
                    moving = true
                    local step = dt / p.def.seconds
                    if p.t < goal then p.t = math.min(goal, p.t + step) else p.t = math.max(goal, p.t - step) end
                    applyPose(p)
                end
            end
        end
        Wait(moving and 0 or 200)
    end
end)

-- ---------------------------------------------------------------- the keyboard: real keys, mouse + camera
local function showTyped()
    duiSend({ type = 'display', mode = 'typing', text = keypad.text })
end

local function closeKeypad(tellServer)
    if not keypad.open then return end
    keypad.open = false
    SetNuiFocus(false, false)
    SendNUIMessage({ action = 'keypad', open = false })
    if keypad.cam then
        RenderScriptCams(false, true, 500, true, true)
        DestroyCam(keypad.cam, false)
        keypad.cam = nil
    end
    duiSend({ type = 'display', mode = 'idle' })
    if tellServer then TriggerServerEvent('abg_safehouse:panel', false) end
end

local function pressKey(id)
    if not keypad.open then return end
    local k = keys[id]
    if not k then return end
    attachKey(k, true)
    SetTimeout(90, function()
        if k.obj and DoesEntityExist(k.obj) and parts.panel.obj then attachKey(k, false) end
    end)
    SendNUIMessage({ action = 'sound', name = 'key' .. math.random(0, 3), volume = 0.8 * Config.SoundVolume })
    if keypad.busy or GetGameTimer() < keypad.lockedUntil then return end
    if id == 'DEL' then
        keypad.text = keypad.text:sub(1, -2)
        showTyped()
    elseif id == 'ENT' then
        if #keypad.text > 0 then
            keypad.busy = true
            duiSend({ type = 'display', mode = 'checking' })
            TriggerServerEvent('abg_safehouse:code', keypad.text)
        end
    elseif #keypad.text < Config.MaxCodeLength then
        keypad.text = keypad.text .. id
        showTyped()
    end
end

AddEventHandler('abg_safehouse:pressKey', pressKey)      -- local only (same as pressing the key by hand)

local function keyAtCursor(nx, ny)
    -- project every key onto the screen and take the one under the cursor
    local panelObj = parts.panel.obj
    if not panelObj then return nil end
    local aspect = GetAspectRatio(false)
    local best, bestD = nil, 1e9
    local top = -L.panel.thick - 0.009
    for _, k in ipairs(keyOrder) do
        local half = k.def.w * 0.5
        local n = math.max(1, math.floor(k.def.w / 0.027 + 0.5))          -- wide keys: test several points along them
        for i = 1, n do
            local ox = k.def.x - half + (i - 0.5) * (k.def.w / n)
            local c = GetOffsetFromEntityInWorldCoords(panelObj, ox, top, k.def.z)
            local e = GetOffsetFromEntityInWorldCoords(panelObj, ox + 0.0135, top, k.def.z)
            local ok, sx, sy = GetScreenCoordFromWorldCoord(c.x, c.y, c.z)
            local ok2, ex, ey = GetScreenCoordFromWorldCoord(e.x, e.y, e.z)
            if ok and ok2 then
                local r = math.sqrt(((ex - sx) * aspect) ^ 2 + (ey - sy) ^ 2)   -- half a key on screen
                local dist = math.sqrt(((nx - sx) * aspect) ^ 2 + (ny - sy) ^ 2)
                if dist < r * 1.15 and dist < bestD then best, bestD = k.def.id, dist end
            end
        end
    end
    return best
end

local function openKeypad(lockMs)
    if keypad.open then return end
    keypad.open, keypad.text, keypad.busy = true, '', false
    keypad.lockedUntil = GetGameTimer() + (lockMs or 0)
    local c = Config.KeypadCamera
    local from, at = ABG_World(L.panel.hinge + c.from), ABG_World(L.panel.hinge + c.at)
    keypad.cam = CreateCam('DEFAULT_SCRIPTED_CAMERA', true)
    SetCamCoord(keypad.cam, from.x, from.y, from.z)
    PointCamAtCoord(keypad.cam, at.x, at.y, at.z)
    SetCamFov(keypad.cam, c.fov)
    SetCamNearClip(keypad.cam, 0.03)
    RenderScriptCams(true, true, 700, true, true)
    SetNuiFocus(true, true)
    SendNUIMessage({ action = 'keypad', open = true })
    if (lockMs or 0) > 0 then
        duiSend({ type = 'display', mode = 'locked', ms = lockMs })
    else
        duiSend({ type = 'display', mode = 'ready' })
    end
    CreateThread(function()
        local nextCheck = 0
        while keypad.open do
            local ped = PlayerPedId()
            SetEntityLocallyInvisible(ped)               -- keep the player's body out of the close-up
            HideHudAndRadarThisFrame()
            local now = GetGameTimer()
            if now > nextCheck then                      -- leave the keyboard if the player dies or is moved away
                nextCheck = now + 400
                if IsEntityDead(ped) or #(GetEntityCoords(ped) - ABG_World(L.panel.hinge)) > Config.UseDistance + 1.5 or not target.panel then
                    closeKeypad(true)
                end
            end
            Wait(0)
        end
    end)
end

RegisterNetEvent('abg_safehouse:panelAnswer', function(granted, lockMs)
    if granted then
        -- wait for the plate to finish flipping down, then move the camera in
        SetTimeout(math.floor(L.panel.seconds * 1000 * 0.5), function() openKeypad(lockMs) end)
    end
end)

RegisterNetEvent('abg_safehouse:codeAnswer', function(status, ms)
    keypad.busy = false
    if status == 'ok' then
        duiSend({ type = 'display', mode = 'granted' })
        SendNUIMessage({ action = 'sound', name = 'grant', volume = 0.8 * Config.SoundVolume })
        keypad.busy = true
        SetTimeout(1100, function() closeKeypad(true) end)
    else
        keypad.text = ''
        keypad.lockedUntil = GetGameTimer() + (ms or 0)
        if status == 'wrong' then
            SendNUIMessage({ action = 'sound', name = 'deny', volume = 0.8 * Config.SoundVolume })
        end
        duiSend({ type = 'display', mode = status == 'wrong' and 'denied' or 'locked', ms = ms or 0 })
    end
end)

RegisterNUICallback('click', function(data, cb)
    if keypad.open and type(data.x) == 'number' and type(data.y) == 'number' then
        local id = keyAtCursor(data.x, data.y)
        if id then pressKey(id) end
    end
    cb('ok')
end)

RegisterNUICallback('key', function(data, cb)          -- typing on the real keyboard presses the same 3D keys
    if keypad.open and type(data.id) == 'string' and keys[data.id] then pressKey(data.id) end
    cb('ok')
end)

RegisterNUICallback('close', function(_, cb)
    closeKeypad(true)
    cb('ok')
end)

-- ---------------------------------------------------------------- ox_target
local function addZone(localPos, radius, label, icon, onSelect)
    zones[#zones + 1] = exports.ox_target:addSphereZone({
        coords = ABG_World(localPos),
        radius = radius,
        debug = false,
        options = { { name = 'abg_safehouse_' .. #zones, label = label, icon = icon, distance = Config.UseDistance, onSelect = onSelect } },
    })
end

CreateThread(function()
    addZone(L.lamp.pos + vec3(0.0, 0.0, 0.28), 0.32, Config.Labels.lamp, 'fa-solid fa-lightbulb', function()
        TriggerServerEvent('abg_safehouse:lamp')
    end)
    addZone(L.panel.hinge + vec3(0.0, 0.0, L.panel.size * 0.5), 0.25, Config.Labels.panel, 'fa-solid fa-hand', function()
        TriggerServerEvent('abg_safehouse:panel', true)
    end)
    addZone(L.button + vec3(0.0, -0.05, 0.0), 0.2, Config.Labels.button, 'fa-solid fa-circle-dot', function()
        playSound('button', L.button, 10.0)
        TriggerServerEvent('abg_safehouse:button')
    end)
end)

-- ---------------------------------------------------------------- clean stop / restart
AddEventHandler('onResourceStop', function(res)
    if res ~= RES then return end
    closeKeypad(false)
    despawn()
    for _, id in ipairs(zones) do
        pcall(function() exports.ox_target:removeZone(id) end)
    end
end)
