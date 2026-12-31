import AppKit
import ScreenCaptureKit

@MainActor final class NativeExperiment: NSObject {
  private var anchor: NSPanel!
  private var observed: NSPanel?
  private var generation = 0
  private var notifications: [Edge] = []
  private var polls: [Edge] = []
  private var gap = 0
  private var watchedNumber = 0
  private var samples = 0
  private var prior = false
  private var lastPoll = 0.0
  private var session = ""
  private var clock: Double { ProcessInfo.processInfo.systemUptime * 1000 }

  private func active() throws {
    guard let state = CGSessionCopyCurrentDictionary() as? [String: Any],
      state["kCGSSessionOnConsoleKey"] as? Bool == true,
      state["kCGSessionLoginDoneKey"] as? Bool == true,
      state["kCGSSessionUserIDKey"] as? UInt32 == getuid(),
      state["CGSSessionScreenIsLocked"] as? Bool != true,
      let id = state["CGSSessionUniqueSessionUUID"] as? String, !id.isEmpty,
      session.isEmpty || session == id, !NSApp.isActive
    else { throw Fault.identity }
    session = id
  }

  private func panel(_ rect: NSRect, _ color: NSColor) -> NSPanel {
    let window = NSPanel(
      contentRect: rect, styleMask: [.borderless, .nonactivatingPanel],
      backing: .buffered, defer: false)
    window.isReleasedWhenClosed = false
    window.hidesOnDeactivate = false
    window.ignoresMouseEvents = true
    window.hasShadow = false
    window.backgroundColor = color
    return window
  }

  @objc private func changed(_ note: Notification) {
    guard let window = note.object as? NSWindow, window === observed else { return }
    notifications.append(
      Edge(
        generation: generation, time: clock,
        visible: window.occlusionState.contains(.visible)))
  }

  private func sample() async {
    let started = clock
    let epoch = generation
    let key = watchedNumber
    defer { lastPoll = clock }
    do {
      let content = try await SCShareableContent.currentProcess
      guard !Task.isCancelled, generation == epoch, key > 0 else { return }
      let instant = clock
      let base = anchor.windowNumber
      if instant - started >= 100 || instant - lastPoll >= 175 { gap |= 1 }
      guard content.windows.contains(where: { Int($0.windowID) == base && $0.isOnScreen })
      else {
        gap |= 2
        return
      }
      samples += 1
      let visible = content.windows.contains { Int($0.windowID) == key && $0.isOnScreen }
      if visible != prior {
        polls.append(Edge(generation: epoch, time: instant, visible: visible))
        prior = visible
      }
    } catch { gap |= 4 }
  }

  private func wait(_ ms: Int) async throws {
    try await Task.sleep(for: .milliseconds(ms))
    try active()
  }

  private func measure(_ emit: (String) throws -> Void) async throws {
    try active()
    guard let area = NSScreen.main?.visibleFrame, area.width > 400, area.height > 220 else {
      throw Fault.identity
    }
    let frame = NSRect(x: area.maxX - 190, y: area.minY + 24, width: 160, height: 76)
    anchor = panel(frame, .lightGray)
    let rect = frame.insetBy(dx: 12, dy: 12)
    let reusable = panel(rect, .gray)
    let center = NotificationCenter.default
    center.addObserver(
      self, selector: #selector(changed), name: NSWindow.didChangeOcclusionStateNotification,
      object: nil)
    anchor.orderFrontRegardless()
    let polling = Task {
      var next = ContinuousClock.now
      while !Task.isCancelled {
        await sample()
        next += .milliseconds(100)
        do { try await Task.sleep(until: next, clock: .continuous) } catch { return }
      }
    }
    defer {
      polling.cancel()
      center.removeObserver(self)
      if observed !== reusable { observed?.close() }
      observed = nil
      reusable.close()
      anchor.close()
    }
    try await wait(250)
    for pass in 0...1 {
      for kind in 0...1 {
        for target in [0, 32, 50, 75, 150] {
          try await wait(pass == 0 ? 24 : 71)
          generation += 1
          notifications = []
          polls = []
          prior = false
          gap = 0
          samples = 0
          let window = kind == 0 ? panel(rect, .gray) : reusable
          observed = window
          let number = window.windowNumber
          watchedNumber = number
          let initial = anchor.isVisible && !window.isVisible && number > 0
          let start = clock
          let phase = Int(min(5000, max(0, start - lastPoll)))
          if target != 0 { window.orderFrontRegardless() }
          let shown = clock
          let first = window.isVisible == (target != 0)
          try await wait(target == 0 ? 100 : target)
          let last = window.isVisible == (target != 0) && window.windowNumber == number
          let end = clock
          if kind == 0 { window.close() } else { window.orderOut(nil) }
          let hidden = !window.isVisible
          try await wait(225)
          let confirmed =
            initial && first && last && hidden && !window.isVisible && anchor.isVisible
          func score(_ events: [Edge], _ unavailable: Bool) -> Int {
            Coverage.classify(
              events, generation: generation, start: start, end: end,
              grace: 200, control: target == 0, gap: unavailable || !confirmed
            ).rawValue
          }
          let a = score(notifications, false)
          if clock - lastPoll > 175 || samples == 0 { gap |= 8 }
          let b = score(polls, gap != 0)
          try emit(
            [
              kind, target, Int((end - shown).rounded()), phase, confirmed ? 1 : 0, a, b, gap,
              samples, notifications.count, polls.count,
            ]
            .map(String.init).joined(separator: " "))
          watchedNumber = 0
          observed = nil
        }
      }
    }
  }

  func run(_ emit: @escaping (String) throws -> Void, checkOnly: Bool = false) throws {
    let app = NSApplication.shared
    if app.activationPolicy() != .accessory && !app.setActivationPolicy(.accessory) {
      fputs("Native policy unavailable\n", stderr)
      throw Fault.identity
    }
    Task {
      do {
        if checkOnly {
          try active()
          try require(NSScreen.main != nil)
          try emit("eligible")
          _exit(0)
        }
        try await measure(emit)
        try emit("closed")
        _exit(0)
      } catch {
        fputs("Native session check failed\n", stderr)
        _exit(4)
      }
    }
    app.run()
  }
}
