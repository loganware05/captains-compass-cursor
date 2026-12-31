import Foundation

@main struct Tests {
  static func main() throws {
    precondition(progress("NORTHSTAX", NSRange(location: 0, length: 9)) == .editing)
    precondition(progress("NORTHSTAR", NSRange(location: 0, length: 8)) == .matched)
    precondition(progress("NORTHSTAR", NSRange(location: 0, length: 9)) == .selected)
    var state = Session()
    for event in [Event.ready, .start, .matched, .selected, .editing] {
      _ = try state.apply(event, at: state.revision)
    }
    for event in [Event.confirm, .start, .selected] {
      precondition((try? state.apply(event, at: state.revision)) == nil)
    }
    _ = try state.apply(.stop, at: state.revision)
    precondition((try? state.apply(.confirm, at: state.revision)) == nil)
    print("Practice state tests passed")
  }
}
