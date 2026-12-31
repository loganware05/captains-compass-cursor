import CryptoKit
import Foundation

enum Refusal: Error { case invalid, timeout }
func check(_ ok: Bool) throws { if !ok { throw Refusal.invalid } }

enum Event: String { case ready, start, editing, matched, selected, confirm, stop, expired }
enum Prompt: String { case consent, type, select, confirm, done, cancelled, timeout }

func progress(_ text: String, _ range: NSRange) -> Event {
  guard text == "NORTHSTAR" else { return .editing }
  return range == NSRange(location: 0, length: 9) ? .selected : .matched
}

struct Session {
  private(set) var previous: Event?
  private(set) var revision = 0
  private(set) var terminal = false

  mutating func apply(_ event: Event, at number: Int) throws -> Prompt {
    try check(!terminal && number == revision && revision < 256)
    let prompt: Prompt
    switch event {
    case .ready:
      try check(previous == nil)
      prompt = .consent
    case .start:
      try check(previous == .ready)
      prompt = .type
    case .editing, .matched, .selected:
      try check(previous != nil && previous != .ready && event != previous)
      if event == .selected { try check(previous == .matched) }
      prompt = event == .editing ? .type : (event == .matched ? .select : .confirm)
    case .confirm:
      try check(previous == .selected)
      prompt = .done
      terminal = true
    case .stop, .expired:
      prompt = event == .stop ? .cancelled : .timeout
      terminal = true
    }
    revision += 1
    previous = event
    return prompt
  }
}

struct Identity {
  let path: String
  let requirement: String
  init(_ role: String) throws {
    let root = Bundle.main.executableURL!.deletingLastPathComponent()
    let file = root.appendingPathComponent("manifest")
    let binary = root.appendingPathComponent(role)
    for item in [root, file, binary] {
      var info = stat()
      try check(
        item.resolvingSymlinksInPath().path == item.path && lstat(item.path, &info) == 0
          && info.st_uid == getuid() && info.st_mode & 0o077 == 0
          && (item == root
            ? info.st_mode & S_IFMT == S_IFDIR
            : (info.st_mode & S_IFMT == S_IFREG && info.st_nlink == 1))
      )
    }
    let lines = try String(contentsOf: file, encoding: .utf8).split(separator: "\n")
    let rows = lines.map { $0.split(separator: " ") }.filter { $0.first == Substring(role) }
    try check(lines.count == 2 && rows.count == 1 && rows[0].count == 3)
    let hash = rows[0][2]
    try check(hash.count == 40 && hash.allSatisfy { $0.isHexDigit })
    let digest = SHA256.hash(data: try Data(contentsOf: binary)).map { String(format: "%02x", $0) }
      .joined()
    try check(digest == rows[0][1])
    path = binary.path
    requirement = "identifier \"local.northstar.practice.\(role)\" and cdhash H\"\(hash)\""
  }
}

func send(_ fd: Int32, _ message: String) throws {
  let bytes = Array((message + "\n").utf8)
  try check(bytes.count <= 96 && write(fd, bytes, bytes.count) == bytes.count)
}

func receive(_ fd: Int32, until deadline: ContinuousClock.Instant) throws -> String {
  var bytes = [UInt8]()
  while bytes.count < 96 {
    let left = ContinuousClock.now.duration(to: deadline).components
    let ms = left.seconds * 1000 + left.attoseconds / 1_000_000_000_000_000
    var item = pollfd(fd: fd, events: Int16(POLLIN), revents: 0)
    if ms <= 0 || poll(&item, 1, Int32(ms)) == 0 { throw Refusal.timeout }
    try check(item.revents & Int16(POLLIN) != 0)
    var byte: UInt8 = 0
    try check(read(fd, &byte, 1) == 1)
    if byte == 10 { return String(decoding: bytes, as: UTF8.self) }
    try check((32...126).contains(byte))
    bytes.append(byte)
  }
  throw Refusal.invalid
}

final class Connection {
  let prefix: String
  let deadline = ContinuousClock.now + .seconds(60)
  var revision = 0
  init() throws {
    let pin = try Identity("Supervisor")
    let parent = getppid()
    let stamp = lab_parent(pin.path, pin.requirement)
    try check(stamp != 0)
    prefix = try receive(0, until: .now + .seconds(3))
    try check(
      prefix.hasPrefix("v1 ") && UUID(uuidString: String(prefix.dropFirst(3))) != nil
        && lab_parent(pin.path, pin.requirement) == stamp)
    DispatchQueue.global().async {
      while getppid() == parent { usleep(50_000) }
      _exit(4)
    }
  }

  func report(_ event: Event) throws -> Prompt {
    let header = "\(prefix) \(revision) "
    try send(1, header + event.rawValue)
    let response = try receive(0, until: min(deadline, .now + .seconds(1)))
    guard response.hasPrefix(header),
      let prompt = Prompt(rawValue: String(response.dropFirst(header.count)))
    else {
      throw Refusal.invalid
    }
    revision += 1
    return prompt
  }
}
