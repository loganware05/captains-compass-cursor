import AppKit
import ScreenCaptureKit
import Security

// Metadata only. No frames, window titles, app lists or persistent jobs.
@main struct FilterProbe {
    @MainActor static func candidates() -> Set<CGWindowID>? {
        guard let windows = CGWindowListCopyWindowInfo(.optionOnScreenOnly, 0)
            as? [[String: Any]], NSScreen.screens.count == 1 else { return nil }
        var ids = Set<CGWindowID>()
        for w in windows {
            guard let pid = w["kCGWindowOwnerPID"] as? Int32,
                  let id = w["kCGWindowNumber"] as? CGWindowID else { return nil }
            if NSRunningApplication(processIdentifier: pid)?.bundleIdentifier != nil { continue }
            var guest: SecCode?
            var requirement: SecRequirement?
            let flags = SecCSFlags()
            guard SecCodeCopyGuestWithAttributes(nil, [kSecGuestAttributePid as String: pid] as CFDictionary, flags, &guest) == errSecSuccess,
                  let guest,
                  SecRequirementCreateWithString("anchor apple and identifier \"com.apple.WindowServer\"" as CFString, flags, &requirement) == errSecSuccess,
                  let requirement, SecCodeCheckValidity(guest, flags, requirement) == errSecSuccess
            else { return nil }
            ids.insert(id)
        }
        return ids.count == 2 ? ids : nil
    }

    @MainActor static func main() async {
        guard let before = candidates() else { print("Unexpected owner set"); exit(2) }
        guard CGPreflightScreenCaptureAccess() else { print("Screen Recording permission required"); exit(3) }
        do {
            let content = try await SCShareableContent.excludingDesktopWindows(false, onScreenWindowsOnly: false)
            let matches = content.windows.filter { before.contains($0.windowID) }
            guard before == candidates(), content.displays.count == 1 else { print("Unstable display"); exit(4) }
            print("WindowServer IDs available for native exclusion: \(matches.count)/2")
            guard Set(matches.map(\.windowID)) == before, matches.count == 2 else { exit(5) }
        } catch { print("Shareable content unavailable"); exit(6) }
    }
}
