import ActivityKit
import Foundation

struct StudyActivityAttributes: ActivityAttributes {
    struct ContentState: Codable, Hashable {
        let startedAt: Date?
        let accumulatedSeconds: Int
        let isRunning: Bool
    }

    let subjectName: String
}
