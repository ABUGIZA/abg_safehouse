-- Settings both sides may see. The door code is NOT here: it lives in server/config.lua.
Config = {}

Config.DoorOpenSeconds = 20     -- the secret door closes by itself after this long
Config.LockoutSeconds = 3       -- wait after a wrong code
Config.MaxCodeLength = 10

Config.UseDistance = 2.0        -- how close a player must be to use the lamp / panel / button (checked on the server too)

-- ox_target labels. Kept vague on purpose so they do not give the secret away.
Config.Labels = {
    lamp = 'Lamp',
    panel = 'Panel',
    button = 'Door',
}

Config.SoundRange = 22.0        -- metres at which the bed / door sounds fade to nothing
Config.SoundVolume = 0.9        -- 0..1 master volume of this resource's sounds

-- Close-up camera of the keyboard, relative to the panel hinge (house-local metres: x right-left, y out of the wall, z up)
Config.KeypadCamera = { from = vec3(0.0, 0.74, 0.50), at = vec3(0.0, 0.09, 0.125), fov = 44.0 }

-- Shared helper: house-local position -> world position.
local rad = math.rad(ABG_LAYOUT.heading)
local c, s = math.cos(rad), math.sin(rad)

function ABG_World(p)
    local o = ABG_LAYOUT.origin
    return vec3(o.x + c * p.x - s * p.y, o.y + s * p.x + c * p.y, o.z + p.z)
end

function ABG_Local(p)
    local o = ABG_LAYOUT.origin
    local dx, dy = p.x - o.x, p.y - o.y
    return vec3(c * dx + s * dy, -s * dx + c * dy, p.z - o.z)
end
