-- Runs in Mesen (headless, started by test/mesen.py). One log line for every tick:
-- tick, NMI count, cycles of the tasks without NMI, cycles of its NMIs, checksum of the game state.
-- Buttons are put into the game's own pad variables, so both ROMs get them at the same NMI.
local out, last, play = os.getenv("OUT"), tonumber(os.getenv("FRAMES")), os.getenv("PLAY") == "1"
local ram = emu.memType.nesInternalRam
local f = io.open(out .. "/log.txt", "w")
local n, tick, start, done, nmi0, nmis, prevA = 0, 0, nil, nil, 0, 0, false
local cc = function() local s = emu.getState(); return s["cpu.cycleCount"] end
local buttons = { 0x01, 0x01, 0x81, 0x41, 0x40, 0x02, 0x44, 0x01, 0x08, 0x81, 0xC0 }
local function pad()
  if n > 200 and n <= 206 then return 0x10 end
  if n > 280 and n <= 284 then return 0x80 end   -- the file screen of the enhanced ROM; in the original this does nothing
  if not play or n < 1300 then return 0 end
  local i = (n // 23 * 7 + n // 161) % #buttons + 1
  local b = buttons[i]
  if n % 6 > 3 then b = b & 0xBF end          -- let go of B now and then
  return b
end
local late = { [0x31]=1, [0x34]=1, [0x46]=1, [0x50]=1, [0x51]=1, [0x56]=1, [0x57]=1, [0x58]=1, [0x59]=1, [0x5A]=1 }
local function sum()
  local h = 0
  for a = 0, 0x71F do
    if (a < 0x100 or a >= 0x400) and not late[a] then h = (h * 31 + emu.read(a, ram)) & 0xFFFFFFFF end
  end
  return h
end
local function on(a, fn) emu.addMemoryCallback(fn, emu.callbackType.exec, a, a, emu.cpuType.nes) end
on(0xC0F0, function() n = n + 1; nmi0 = cc() end)
on(0xC277, function() if start and not done then nmis = nmis + cc() - nmi0 end end)
local old = 0
on(0xC226, function() old = emu.read(0x42, ram) end)      -- before the pads are read: $42 as the game left it
on(0xC229, function()
  local b = pad(); local a = b & 0x80 ~= 0
  emu.write(0x42, b, ram); emu.write(0x43, (a and old & 0x80 ~= 0) and (b & 0x7F) or b, ram); prevA = a
end)
on(0xC3A2, function() start = cc(); done = nil; nmis = 0 end)
on(0xC395, function()
  if start and not done then
    done = cc(); tick = tick + 1
    f:write(string.format("%d %d %d %d %08X\n", tick, n, done - start - nmis, nmis, sum()))
  end
end)
for _, k in ipairs({ 190, 1400, 2400 }) do _G["s" .. k] = k end
emu.addEventCallback(function()
  if n == 190 or n == 1500 or n == 2500 then
    local fh = io.open(out .. "/shot" .. n .. ".png", "wb"); fh:write(emu.takeScreenshot()); fh:close()
  end
  if n >= last or n == 0 and emu.getState()["ppu.frameCount"] > 600 then f:write("end " .. n .. "\n"); f:close(); emu.stop(0) end
end, emu.eventType.endFrame)
