import AppKit

@main struct Tests {
    @MainActor static func main() async throws {
        try allowed(targetPin.bundle)
        for name in ["com.1password.1password","com.bitwarden.desktop","org.keepassxc.keepassxc",
                     "com.apple.keychainaccess","com.apple.Passwords","com.apple.systempreferences"] {
            do { try allowed(name); fatalError() } catch Refusal.excluded {}
        }
        for name in ["untrusted",targetPin.bundle+"\0bad",foreignPin.bundle] {
            precondition((try? allowed(name)) == nil)
        }
        for line in ["0","07","1a","4294967296","", "-1"] { precondition((try? handshake(line)) == nil) }
        precondition((try? unique([1,1])) == nil && (try? unique([Int]())) == nil)
        let valid = Binding(pid:4,birth:5,id:6,display:7,frame:CGRect(x:20,y:20,width:480,height:320),
                            content:CGRect(x:0,y:0,width:480,height:320),scale:2,width:960,height:640)
        for scenario in ["ok","pid","restart","id","move","resize","scale","display","grant","timeout","focus","closed","minimized","late"] {
            var checks=0, requests=0, accepted=0
            let deadline = ContinuousClock.now.advanced(by:scenario == "timeout" ? .seconds(-1) : .seconds(1))
            do {
                try await guardedFrame({
                    checks += 1
                    if scenario == "grant" { throw Refusal.permission }
                    if checks == 1 { return valid }
                    if ["focus","closed","minimized"].contains(scenario) {throw Refusal.selection}
                    return Binding(pid:scenario == "pid" ? 8:4, birth:scenario == "restart" ? 6:5,
                      id:scenario == "id" ? 9:6, display:scenario == "display" ? 12:7,
                      frame:valid.frame.offsetBy(dx:scenario == "move" ? 1:0,dy:0),content:valid.content,
                      scale:scenario == "scale" ? 1:2,width:scenario == "resize" ? 800:960,height:640)
                }, { _ in
                    requests += 1
                    if scenario == "late" {try await Task.sleep(for:.milliseconds(1100))}
                    return true
                }, { _ in accepted += 1 }, deadline:deadline)
                precondition(scenario == "ok")
            } catch { precondition(scenario != "ok") }
            precondition(requests == (["grant","timeout"].contains(scenario) ? 0:1))
            precondition(accepted == (scenario == "ok" ? 1:0))
        }
        let bad = Pin(name:targetPin.name,bundle:targetPin.bundle,digest:"invalid",requirement:targetPin.requirement)
        precondition((try? Fixture(bad).verifyFile()) == nil)
        print("Window policy, selection and delivery checks passed")
    }
}
