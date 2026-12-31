import AppKit

@MainActor final class ConsentPanel: NSObject {
  private let panel = NSPanel(contentRect: NSRect(x: 0, y: 0, width: 440, height: 175),
    styleMask: [.titled, .nonactivatingPanel], backing: .buffered, defer: false)
  private let start = NSButton()
  private let prompt = NSTextField(labelWithString: "Waiting for the synthetic window…")
  private weak var runner: CompareRunner?
  private var monitors: [Any] = []
  private var watch: Task<Void, Never>?

  var ready: Bool {
    monitors.count == 2 && panel.isVisible && panel.occlusionState.contains(.visible)
      && panel.screen?.visibleFrame.contains(panel.frame) == true
  }

  func show(_ runner: CompareRunner) throws {
    self.runner = runner
    panel.title = "NorthStar · Synthetic481"
    panel.level = .floating
    panel.hidesOnDeactivate = false
    panel.isReleasedWhenClosed = false
    let method = runner.method == .stream ? "Stream" : "Screenshot"
    let info = NSTextField(wrappingLabelWithString:
      "\(method) · One synthetic sample, discarded after validation. No audio. Stop or double Escape to cancel. Ends within 60 seconds.")
    info.frame = NSRect(x: 16, y: 95, width: 406, height: 66)
    prompt.frame = NSRect(x: 16, y: 62, width: 408, height: 26)
    start.title = "Start"
    start.target = self
    start.action = #selector(beginCapture)
    start.isEnabled = false
    start.frame = NSRect(x: 12, y: 12, width: 180, height: 38)
    start.setAccessibilityHelp("Control Option Command G after the Escape test.")
    let stop = NSButton(title: "Stop", target: self, action: #selector(cancelTrial))
    stop.frame = NSRect(x: 238, y: 12, width: 180, height: 38)
    stop.setAccessibilityHelp("Cancel immediately or press Escape twice.")
    for view in [info, prompt, start, stop] as [NSView] { panel.contentView?.addSubview(view) }
    guard let screen = NSScreen.main else { throw Reason.geometry }
    panel.setFrameTopLeftPoint(NSPoint(x: screen.visibleFrame.minX + 8, y: screen.visibleFrame.maxY - 8))
    panel.orderFrontRegardless()
    if let token = NSEvent.addGlobalMonitorForEvents(matching: .keyDown, handler: {
      [weak self] event in self?.key(event)
    }) { monitors.append(token) }
    if let token = NSEvent.addLocalMonitorForEvents(matching: .keyDown, handler: {
      [weak self] event in self?.key(event); return event
    }) { monitors.append(token) }
    guard monitors.count == 2 else { throw Reason.policy }
    watch = Task { [weak runner] in
      while !Task.isCancelled {
        do { try await Task.sleep(for: .milliseconds(50)) } catch { return }
        guard runner?.healthy() == true else { return }
      }
    }
  }

  private func key(_ event: NSEvent) {
    let flags = event.modifierFlags.intersection(.deviceIndependentFlagsMask)
    if event.keyCode == 53 {
      runner?.escape(event.timestamp, repeated: event.isARepeat, modified: !flags.isEmpty)
    } else if !event.isARepeat && event.keyCode == 5 && flags == [.control, .option, .command] {
      beginCapture()
    }
  }
  @objc private func beginCapture() { if start.isEnabled { runner?.start() } }
  @objc private func cancelTrial() { runner?.stop(.cancelled) }
  func readyForProbe() {
    prompt.stringValue = "Press Escape twice quickly to test Stop."
  }
  func enable(_ enabled: Bool) {
    start.isEnabled = enabled
    prompt.stringValue = enabled ? "Stop tested. Click Start or press ⌃⌥⌘G." : "Checking sample. Stop remains available."
  }
  func close() {
    watch?.cancel()
    monitors.forEach { NSEvent.removeMonitor($0) }
    monitors.removeAll()
    panel.orderOut(nil)
    runner = nil
  }
}
