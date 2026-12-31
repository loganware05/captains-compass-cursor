// Compiled only by the test target. No AppKit, text input or production switch.
import Foundation

@main struct Peer {
  static func main() throws {
    let link = try Connection()
    let mode = try String(
      contentsOf: Bundle.main.executableURL!.deletingLastPathComponent()
        .appendingPathComponent("case"), encoding: .utf8)
    let ready = try link.report(.ready)
    try check(ready == .consent)
    switch mode {
    case "hang", "orphan":
      fputs("waiting\n", stderr)
      while true { pause() }
    case "version": try send(1, "v2 wrong 1 start")
    case "stop": _ = try link.report(.stop)
    case "stale": try send(1, link.prefix + " 0 start")
    case "malformed": try send(1, "sentinel-private")
    case "repeat":
      _ = try link.report(.start)
      _ = try? link.report(.start)
    case "cancel", "done", "extra", "changed":
      for event in [Event.start, .editing, .matched, .selected] { _ = try link.report(event) }
      if mode == "changed" { _ = try link.report(.matched) }
      _ = try? link.report(mode == "cancel" ? .stop : .confirm)
      if mode == "extra" { try send(1, "extra") }
    default: exit(4)
    }
  }
}
