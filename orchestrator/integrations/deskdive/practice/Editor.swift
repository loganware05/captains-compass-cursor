import AppKit

// Deliberately small keyboard-only field. No text system, services, pasteboard,
// undo manager, document URL or restoration state.
final class PracticeField: NSView {
  private var letters = ""
  private var all = false
  var changed: (() -> Void)?
  var enabled = false
  var state: Event {
    progress(letters, NSRange(location: 0, length: all ? letters.utf16.count : 0))
  }
  override var acceptsFirstResponder: Bool { enabled }
  override func becomeFirstResponder() -> Bool {
    needsDisplay = true
    return true
  }
  override func resignFirstResponder() -> Bool {
    needsDisplay = true
    return true
  }
  override func mouseDown(with event: NSEvent) {
    guard enabled else { return }
    window?.makeFirstResponder(self)
    all = false
    refresh()
  }
  func clear() {
    letters = ""
    all = false
    needsDisplay = true
  }
  func selectAllLetters() {
    guard enabled, !letters.isEmpty else { return }
    all = true
    refresh()
  }
  override func keyDown(with event: NSEvent) {
    guard enabled else { return }
    let flags = event.modifierFlags.intersection([.command, .control, .option])
    guard flags.isEmpty else { return }
    switch event.keyCode {
    case 48:
      if event.modifierFlags.contains(.shift) {
        window?.selectPreviousKeyView(self)
      } else {
        window?.selectNextKeyView(self)
      }
      return
    case 51:
      if all { letters = "" } else if !letters.isEmpty { letters.removeLast() }
    case 123, 124: break
    default:
      guard let value = event.characters, value.utf8.count == 1,
        let c = value.first, c.isASCII && c.isLetter
      else { return }
      if all { letters = "" }
      if letters.count < 16 { letters += value }
    }
    all = false
    refresh()
  }
  private func refresh() {
    needsDisplay = true
    setAccessibilityValue(all ? "All selected" : "Practice input")
    changed?()
  }
  override func draw(_ dirtyRect: NSRect) {
    let focus = window?.firstResponder === self
    let shape = NSBezierPath(roundedRect: bounds.insetBy(dx: 2, dy: 2), xRadius: 8, yRadius: 8)
    (all ? NSColor.selectedTextBackgroundColor : NSColor.textBackgroundColor).setFill()
    shape.fill()
    (focus ? NSColor.keyboardFocusIndicatorColor : NSColor.separatorColor).setStroke()
    shape.lineWidth = focus ? 3 : 1
    shape.stroke()
    let text = letters + (focus && !all ? "▏" : "")
    (text as NSString).draw(
      at: NSPoint(x: 16, y: 15),
      withAttributes: [
        .font: NSFont.monospacedSystemFont(ofSize: 25, weight: .medium),
        .foregroundColor: all ? NSColor.selectedTextColor : NSColor.textColor,
      ])
  }
}

@MainActor final class Practice: NSObject, NSWindowDelegate {
  let connection: Connection
  let window = NSWindow(
    contentRect: NSRect(x: 0, y: 0, width: 500, height: 310),
    styleMask: [.titled, .closable], backing: .buffered, defer: false)
  let prompt = NSTextField(wrappingLabelWithString: "")
  let field = PracticeField()
  let advance = NSButton()
  var last: Event = .ready
  var terminal = false
  var timer: Timer?
  init(_ connection: Connection) { self.connection = connection }

  func show() throws {
    let response = try connection.report(.ready)
    try check(response == .consent)
    window.delegate = self
    window.isRestorable = false
    window.isReleasedWhenClosed = false
    window.title = "NorthStar · Practice"
    let title = NSTextField(labelWithString: "Select a word")
    title.font = .systemFont(ofSize: 24, weight: .semibold)
    title.frame = NSRect(x: 28, y: 248, width: 440, height: 34)
    prompt.frame = NSRect(x: 28, y: 168, width: 444, height: 72)
    prompt.font = .systemFont(ofSize: 15)
    prompt.stringValue =
      "NorthStar receives progress only. Letters stay in this temporary field and are discarded when you leave. Escape or Stop cancels. The session ends after 60 seconds."
    field.frame = NSRect(x: 28, y: 98, width: 444, height: 60)
    field.setAccessibilityElement(true)
    field.setAccessibilityRole(.textField)
    field.setAccessibilityLabel("Practice letters")
    field.setAccessibilityHelp("Type NORTHSTAR and press Command A. Backspace deletes.")
    field.changed = { [weak self] in self?.update() }
    advance.title = "Start"
    advance.target = self
    advance.action = #selector(next)
    advance.bezelStyle = .rounded
    advance.setAccessibilityHelp("Press Return to start or confirm when enabled.")
    advance.frame = NSRect(x: 252, y: 31, width: 224, height: 40)
    let stop = NSButton(title: "Stop", target: self, action: #selector(cancel))
    stop.frame = NSRect(x: 24, y: 31, width: 110, height: 40)
    stop.keyEquivalent = "\u{1b}"
    for v in [title, prompt, field, advance, stop] as [NSView] { window.contentView?.addSubview(v) }
    window.center()
    DispatchQueue.main.async { [self] in
      NSApp.activate(ignoringOtherApps: true)
      window.makeKeyAndOrderFront(nil)
    }
    timer = Timer.scheduledTimer(withTimeInterval: 0.1, repeats: true) { [weak self] _ in
      MainActor.assumeIsolated {
        guard let self, !self.terminal else { return }
        if ContinuousClock.now >= self.connection.deadline - .seconds(1) { self.end(.expired) }
      }
    }
  }

  func update() {
    guard field.enabled && !terminal else { return }
    let event = field.state
    if event == last || (last == .start && event == .editing) { return }
    guide(event)
  }
  func guide(_ event: Event) {
    advance.isEnabled = false
    do {
      let instruction = try connection.report(event)
      last = event
      switch instruction {
      case .type:
        prompt.stringValue = "Type NORTHSTAR in uppercase. Use Backspace to correct a letter."
      case .select: prompt.stringValue = "Press Command–A to select NORTHSTAR."
      case .confirm:
        prompt.stringValue =
          "All nine letters are selected. Click Confirm completion or press Return."
        advance.isEnabled = true
      default: exit(4)
      }
    } catch { exit(4) }
  }
  @objc func next() {
    guard !terminal && advance.isEnabled && NSApp.isActive && window.isKeyWindow else { return }
    if !field.enabled {
      advance.title = "Confirm completion"
      guide(.start)
      field.enabled = true
      window.makeFirstResponder(field)
    } else if last == .selected && field.state == .selected {
      end(.confirm)
    }
  }
  @objc func cancel() { end(.stop) }
  func windowShouldClose(_ sender: NSWindow) -> Bool {
    cancel()
    return false
  }
  @objc func deactivate() { if field.enabled { cancel() } }
  func end(_ event: Event) {
    guard !terminal else { return }
    terminal = true
    timer?.invalidate()
    field.enabled = false
    field.clear()
    advance.isEnabled = false
    do {
      let outcome = try connection.report(event)
      if outcome == .done && event == .confirm {
        prompt.stringValue = "Practice complete. Your entry has been cleared."
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.7) { exit(0) }
      } else {
        exit(event == .confirm ? 4 : 0)
      }
    } catch { exit(4) }
  }
}

final class PracticeApp: NSApplication {
  weak var practice: Practice?
  override func sendEvent(_ event: NSEvent) {
    if event.type == .keyDown, let practice {
      if event.keyCode == 53 {
        practice.cancel()
        return
      }
      if event.keyCode == 36 {
        if !event.isARepeat { practice.next() }
        return
      }
      if event.modifierFlags.intersection(.deviceIndependentFlagsMask) == [.command],
        event.charactersIgnoringModifiers == "a", practice.window.firstResponder === practice.field
      {
        practice.field.selectAllLetters()
        return
      }
    }
    super.sendEvent(event)
  }
}

@main struct Editor {
  @MainActor static func main() {
    signal(SIGPIPE, SIG_IGN)
    alarm(63)
    do {
      _ = try Identity("Editor")
      let channel = try Connection()
      guard let app = PracticeApp.shared as? PracticeApp else { exit(4) }
      app.setActivationPolicy(.accessory)
      let practice = Practice(channel)
      app.practice = practice
      NotificationCenter.default.addObserver(
        practice, selector: #selector(Practice.deactivate),
        name: NSApplication.didResignActiveNotification, object: app)
      try practice.show()
      withExtendedLifetime(practice) { app.run() }
    } catch { exit(4) }
  }
}
