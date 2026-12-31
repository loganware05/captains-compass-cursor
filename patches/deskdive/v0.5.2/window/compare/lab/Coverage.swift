import Foundation

// Timestamps are milliseconds on the worker's monotonic clock. Never exported.
struct Edge {
  let generation: Int
  let time: Double
  let visible: Bool
}

enum Coverage: Int {
  case pair, partial, miss, unknown, falsePositive, quiet

  static func classify(
    _ events: [Edge], generation: Int, start: Double,
    end: Double, grace: Double, control: Bool, gap: Bool
  ) -> Coverage {
    if gap || start >= end { return .unknown }
    var up = false
    var down = false
    var previous = start
    for event in events {
      guard event.generation == generation, event.time >= previous,
        event.time <= end + grace
      else { return .unknown }
      previous = event.time
      if control { return .falsePositive }
      if event.visible {
        guard !up && !down && event.time < end else { return .unknown }
        up = true
      } else {
        guard !down && event.time >= end else { return .unknown }
        down = true
      }
    }
    if control { return .quiet }
    if up && down { return .pair }
    return up || down ? .partial : .miss
  }

  static func selfTest() throws {
    func result(_ edges: [Edge], gap: Bool = false, control: Bool = false) -> Coverage {
      classify(edges, generation: 1, start: 10, end: 42, grace: 120, control: control, gap: gap)
    }
    let up = Edge(generation: 1, time: 11, visible: true)
    let down = Edge(generation: 1, time: 43, visible: false)
    try require(result([up, down]) == .pair && result([down]) == .partial && result([]) == .miss)
    try require(result([up, down], gap: true) == .unknown && result([down, up]) == .unknown)
    try require(result([up, up]) == .unknown && result([up], control: true) == .falsePositive)
    try require(result([Edge(generation: 2, time: 11, visible: true)]) == .unknown)
    try require(result([Edge(generation: 1, time: 8, visible: true)]) == .unknown)
    try require(result([up, Edge(generation: 1, time: 163, visible: false)]) == .unknown)
  }
}

func runNative() throws {
  let child = try Child("native")
  do {
    try child.command("measure")
    var rows: [[Int]] = []
    for _ in 0..<20 {
      let fields = try child.next(ms: 6000).split(separator: " ")
      let row = fields.compactMap { Int($0) }
      try require(
        fields.count == 11 && row.count == 11 && row.allSatisfy { (0...5000).contains($0) })
      rows.append(row)
    }
    try child.expect("closed")
    try child.finish()
    try child.dispose()
    print(
      "Native: kind target_ms actual_ms phase_ms confirmed appkit inventory gap samples notifications changes"
    )
    for row in rows { print(row.map(String.init).joined(separator: " ")) }
  } catch {
    try child.dispose()
    throw error
  }
}
