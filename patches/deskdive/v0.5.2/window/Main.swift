import AppKit

@main struct Pilot {
    @MainActor static func main() {
        let args = Array(CommandLine.arguments.dropFirst())
        guard args == ["doctor","--json"] || args == ["self-check","--json"] else { exit(2) }
        let mode = ProcessInfo.processInfo.environment["GUIDE_FIXTURE"] ?? "clean"
        guard ["clean","sibling","child","overlap","foreign","denial","stop"].contains(mode) else { exit(2) }
        signal(SIGPIPE, SIG_IGN)
        let app = NSApplication.shared
        app.setActivationPolicy(.prohibited)
        Task { @MainActor in
            let session = Session()
            var refusal: Refusal?
            let check = args[0] == "self-check"
            do {
                try await session.run(mode,check)
            } catch let reason as Refusal { refusal = reason }
              catch { refusal = .capture }
            session.close()
            let passed = refusal == nil
            let result: [String:Any] = [
                "source":"window","reason":refusal?.rawValue ?? "ok",
                "permission":CGPreflightScreenCaptureAccess(),
                "requested":session.requested,"accepted":session.accepted,
                "hud":passed && check,"monitor":passed,"pattern":passed
            ]
            let data = try! JSONSerialization.data(withJSONObject:result,options:.sortedKeys)
            FileHandle.standardOutput.write(data + Data([10]))
            exit(passed ? 0 : 4)
        }
        app.run()
    }
}

extension Session {
    func run(_ mode: String,_ check: Bool) async throws {
        try allowed(target.pin.bundle)
        try target.launch(["sibling","child","overlap"].contains(mode) ? mode : "clean")
        let bundle = target.url.deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
        let options = NSWorkspace.OpenConfiguration()
        options.activates = true
        options.createsNewApplicationInstance = false
        let active: Int32? = await withCheckedContinuation { callback in
            NSWorkspace.shared.openApplication(at:bundle,configuration:options) { app, _ in
                callback.resume(returning:app?.processIdentifier)
            }
        }
        try require(active == target.pid,.identity)
        try await Task.sleep(for:.milliseconds(300))
        try checkFocus()
        try target.ping()
        try require(CGPreflightScreenCaptureAccess(),.permission)
        if mode == "denial" {
            // Let the external test driver bring Settings to the foreground.
            FileManager.default.createFile(atPath:"ready",contents:Data())
            for _ in 0..<60 {
                try await Task.sleep(for:.milliseconds(100))
                try checkFocus()
            }
            throw Refusal.scenario
        }
        if mode == "foreign" {
            _ = try await snapshot()
            try foreign.launch("foreign")
            try await Task.sleep(for:.milliseconds(300))
            _ = try foreign.verifyProcess()
        }
        scenario = mode
        try await observe()
        if check {
            try showHUD()
            try await Task.sleep(for:.milliseconds(400))
            try require(hud?.isVisible == true && hud?.occlusionState.contains(.visible) == true,.hud)
            try await observe()
            try await Task.sleep(for:.milliseconds(450))
            if mode == "stop" {
                for _ in 0..<80 {
                    try await Task.sleep(for:.milliseconds(100))
                    try require(target.child.isRunning,.stopped)
                    try checkFocus()
                }
                throw Refusal.scenario
            }
        }
        try checkFocus()
        try target.ping()
    }
}
