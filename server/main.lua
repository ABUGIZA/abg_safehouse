-- abg_safehouse server: owns the state of the bed, the key panel and the secret door.
-- Clients only ask; every request is checked here (distance, turn, lockout). The code never leaves this side.

local STATE_KEY = 'abg_safehouse'
local state = { bed = false, panel = false, door = false }   -- false = closed / hidden
local panelUser = nil          -- player id currently at the keypad
local lockedUntil = {}         -- [player id] = GetGameTimer() value until which codes are refused
local bedBusyUntil = 0
local doorSerial = 0

local function publish()
    -- state bag: every client gets it, including players who join later
    GlobalState:set(STATE_KEY, { bed = state.bed, panel = state.panel, door = state.door }, true)
end

local function playerLocal(src)
    local ped = GetPlayerPed(src)
    if not ped or ped == 0 then return nil end
    return ABG_Local(GetEntityCoords(ped))
end

local function isNear(src, localPos, radius)
    local p = playerLocal(src)
    return p ~= nil and #(p - localPos) <= radius
end

local function someoneInDoorway()
    local b = ABG_LAYOUT.doorway
    for _, id in ipairs(GetPlayers()) do
        local p = playerLocal(tonumber(id))
        if p and p.x > b.x0 and p.x < b.x1 and p.y > b.y0 and p.y < b.y1 and p.z > b.z - 0.5 and p.z < b.z + 2.5 then
            return true
        end
    end
    return false
end

local function closeDoor()
    doorSerial = doorSerial + 1
    if state.door then
        state.door = false
        publish()
    end
end

local function openDoor()
    doorSerial = doorSerial + 1
    local serial = doorSerial
    if not state.door then
        state.door = true
        publish()
    end
    CreateThread(function()
        Wait(Config.DoorOpenSeconds * 1000)
        -- do not shut the door on someone standing in it; try again every second
        while serial == doorSerial and someoneInDoorway() do Wait(1000) end
        if serial == doorSerial then closeDoor() end
    end)
end

local function releasePanel(src)
    if panelUser == src then
        panelUser = nil
        if state.panel then
            state.panel = false
            publish()
        end
    end
end

-- bedside lamp: lamp on = bed slides open, lamp off = bed slides back (the lamp simply follows state.bed, default off)
RegisterNetEvent('abg_safehouse:lamp', function()
    local src = source
    local now = GetGameTimer()
    if now < bedBusyUntil then return end
    if not isNear(src, ABG_LAYOUT.lamp.pos, Config.UseDistance + 1.0) then return end
    bedBusyUntil = now + math.floor(ABG_LAYOUT.bed.seconds * 1000) + 100
    state.bed = not state.bed
    publish()
end)

-- key panel: take / give back the keypad
RegisterNetEvent('abg_safehouse:panel', function(open)
    local src = source
    if open == true then
        if panelUser and panelUser ~= src then
            TriggerClientEvent('abg_safehouse:panelAnswer', src, false)
            return
        end
        if not isNear(src, ABG_LAYOUT.panel.hinge, Config.UseDistance + 1.0) then
            TriggerClientEvent('abg_safehouse:panelAnswer', src, false)
            return
        end
        panelUser = src
        if not state.panel then
            state.panel = true
            publish()
        end
        local wait = math.max(0, (lockedUntil[src] or 0) - GetGameTimer())
        TriggerClientEvent('abg_safehouse:panelAnswer', src, true, wait)
    else
        releasePanel(src)
    end
end)

-- a code typed on the keypad
RegisterNetEvent('abg_safehouse:code', function(text)
    local src = source
    if panelUser ~= src then return end
    if not isNear(src, ABG_LAYOUT.panel.hinge, Config.UseDistance + 1.5) then return end
    local now = GetGameTimer()
    local wait = (lockedUntil[src] or 0) - now
    if wait > 0 then
        TriggerClientEvent('abg_safehouse:codeAnswer', src, 'locked', wait)
        return
    end
    local ok = type(text) == 'string' and #text > 0 and #text <= Config.MaxCodeLength
        and text:upper() == tostring(ServerConfig.Code):upper()
    if ok then
        openDoor()
        TriggerClientEvent('abg_safehouse:codeAnswer', src, 'ok', 0)
    else
        lockedUntil[src] = now + Config.LockoutSeconds * 1000
        TriggerClientEvent('abg_safehouse:codeAnswer', src, 'wrong', Config.LockoutSeconds * 1000)
    end
end)

-- button inside the secret room: open, or close if already open
RegisterNetEvent('abg_safehouse:button', function()
    local src = source
    if not isNear(src, ABG_LAYOUT.button, Config.UseDistance + 1.0) then return end
    if state.door then
        if not someoneInDoorway() then closeDoor() end
    else
        openDoor()
    end
end)

AddEventHandler('playerDropped', function()
    local src = source
    lockedUntil[src] = nil
    releasePanel(src)
end)

AddEventHandler('onResourceStart', function(res)
    if res == GetCurrentResourceName() then publish() end   -- everything starts closed
end)

AddEventHandler('onResourceStop', function(res)
    if res == GetCurrentResourceName() then GlobalState:set(STATE_KEY, nil, true) end
end)
