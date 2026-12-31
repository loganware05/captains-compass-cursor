// Test target only. Exercise the unchanged signed practice state machine.
import Foundation

@main struct ContractVectors {
  static func main() throws {
    let data = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1]))
    let vectors = try JSONDecoder().decode([[[String]]].self, from: data)
    try check(!vectors.isEmpty)
    for pair in vectors {
      try check(pair.count == 2)
      var session = Session()
      var replies = [String]()
      for (number, code) in pair[0].enumerated() {
        guard let event = Event(rawValue: code),
          let reply = try? session.apply(event, at: number)
        else {
          replies.append("reject")
          break
        }
        replies.append(reply.rawValue)
      }
      try check(replies == pair[1])
    }
    print("Swift practice compatibility passed for \(vectors.count) vectors")
  }
}
