local mach=manager.machine
local mem=mach.devices[":maincpu"].spaces["program"]
local screen=mach.screens[":screen"]
local ports=mach.ioport.ports
local n=0
local route={}
for line in io.lines('full.txt') do route[#route+1]=tonumber(line) end
local file=io.open("full.bin","wb")
local rgb=io.open("full.rgb","wb")
local spin=io.open("full.idle","wb")
local audio=io.open("full.ports","w")
local idle=nil
tap=mem:install_read_tap(0x600b,0x600b,"idle",function(a,d,m) if not idle then idle=mem:read_u8(0x600c) end end)
soundtap=mem:install_write_tap(0xff3c,0xff3e,"sound",function(a,d,m) audio:write(n+1," ",a-0xff3c," ",d,"\n") end)
local function input(port,name,on) ports[port].fields[name]:set_value(on and 1 or 0) end
local function dump(a,b) return mem:read_range(a,b,8) end
local prev=""
sub=emu.add_machine_frame_notifier(function()
 n=n+1
 local s=dump(0x6000,0x6aff)..dump(0x8000,0x83ff)..dump(0xa000,0xa07f)
 file:write(s)
 spin:write(string.pack("<I2",idle or 256));idle=nil
 rgb:write((screen:pixels()))
 local state=s:byte(113).."/"..s:byte(11).."/"..s:byte(651)
 if prev~=state and n>400 then print(n,state,s:byte(0x670-0x600),s:byte(0x2b2),s:byte(0x68));io.stdout:flush() end
 prev=state
 local v=route[n] or 0
 input(":COIN","Coin 1",n>=300 and n<305)
 input(":SW100","1 Player Start",n>=400 and n<405)
 for i,k in ipairs({"Right","Left","Down","Up","Button 1"}) do input(":SW00","P1 "..k,v&(1<<(i-1))~=0) end
 if n==#route+330 then audio:close();rgb:close();spin:close();file:close();mach:exit() end
end)
