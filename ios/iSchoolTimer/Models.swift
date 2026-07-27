import Foundation

struct UserInfo: Codable {
    let id: String
    let username: String
    let displayName: String?
    let role: String

    enum CodingKeys: String, CodingKey {
        case id, username, role
        case displayName = "display_name"
    }
}

struct LoginResponse: Codable {
    let accessToken: String
    let tokenType: String
    let user: UserInfo

    enum CodingKeys: String, CodingKey {
        case user
        case accessToken = "access_token"
        case tokenType = "token_type"
    }
}

struct Subject: Codable, Identifiable, Hashable {
    let id: String
    let name: String
    let description: String?
}

struct SubjectList: Codable {
    let items: [Subject]
    let total: Int
}

struct Stats: Codable {
    let todayFocusSeconds: Int
    let totalFocusSeconds7d: Int
    let weekly: [DailyFocus]

    enum CodingKeys: String, CodingKey {
        case weekly
        case todayFocusSeconds = "today_focus_seconds"
        case totalFocusSeconds7d = "total_focus_seconds_7d"
    }
}

struct DailyFocus: Codable, Identifiable {
    let date: String
    let focusSeconds: Int
    var id: String { date }

    enum CodingKeys: String, CodingKey {
        case date
        case focusSeconds = "focus_seconds"
    }
}

struct LearningAnalytics: Codable {
    let range: AnalyticsRange
    let summary: AnalyticsSummary
    let daily: [AnalyticsDay]
    let subjects: [SubjectInvestment]
    let quality: AnalyticsQuality
}

struct AnalyticsRange: Codable {
    let from: String
    let to: String
}

struct AnalyticsSummary: Codable {
    let studyMinutes: Int
    let activeDays: Int
    let streakDays: Int
    let tasksTotal: Int
    let tasksCompleted: Int
    let completionRate: Double
    let plannedMinutes: Int
    let reportedTaskMinutes: Int
    let onTimeRate: Double?
    let estimateAccuracy: Double?
    let completedChapters: Int
    let totalChapters: Int

    enum CodingKeys: String, CodingKey {
        case studyMinutes = "study_minutes"
        case activeDays = "active_days"
        case streakDays = "streak_days"
        case tasksTotal = "tasks_total"
        case tasksCompleted = "tasks_completed"
        case completionRate = "completion_rate"
        case plannedMinutes = "planned_minutes"
        case reportedTaskMinutes = "reported_task_minutes"
        case onTimeRate = "on_time_rate"
        case estimateAccuracy = "estimate_accuracy"
        case completedChapters = "completed_chapters"
        case totalChapters = "total_chapters"
    }
}

struct AnalyticsDay: Codable, Identifiable {
    let date: String
    let studyMinutes: Int
    let watchedMinutes: Int
    let focusMinutes: Int
    let tasksTotal: Int
    let tasksCompleted: Int
    let completionRate: Double
    var id: String { date }

    enum CodingKeys: String, CodingKey {
        case date
        case studyMinutes = "study_minutes"
        case watchedMinutes = "watched_minutes"
        case focusMinutes = "focus_minutes"
        case tasksTotal = "tasks_total"
        case tasksCompleted = "tasks_completed"
        case completionRate = "completion_rate"
    }
}

struct SubjectInvestment: Codable, Identifiable {
    let subjectID: String
    let subjectName: String
    let minutes: Int
    let percentage: Double
    var id: String { subjectID }

    enum CodingKeys: String, CodingKey {
        case minutes, percentage
        case subjectID = "subject_id"
        case subjectName = "subject_name"
    }
}

struct AnalyticsQuality: Codable {
    let rushed: Int
    let balanced: Int
    let easy: Int

    enum CodingKeys: String, CodingKey {
        case rushed = "仓促"
        case balanced = "正好"
        case easy = "轻松"
    }
}

struct APIEnvelope<T: Codable>: Codable {
    let code: Int
    let data: T
}

struct PendingFocusRecord: Codable, Identifiable, Equatable {
    let id: String
    let subjectID: String
    let subjectName: String
    let focusSeconds: Int
    let date: String
    let createdAt: Date

    enum CodingKeys: String, CodingKey {
        case id, subjectName, date, createdAt
        case subjectID = "subject_id"
        case focusSeconds = "focus_seconds"
    }
}

struct SyncBatchRequest: Codable {
    let records: [SyncRecord]
}

struct SyncRecord: Codable {
    let recordID: String
    let subjectID: String
    let focusSeconds: Int
    let date: String

    enum CodingKeys: String, CodingKey {
        case date
        case recordID = "record_id"
        case subjectID = "subject_id"
        case focusSeconds = "focus_seconds"
    }
}

struct BatchSyncData: Codable {
    let acceptedRecordIDs: [String]
    let duplicateRecordIDs: [String]

    enum CodingKeys: String, CodingKey {
        case acceptedRecordIDs = "accepted_record_ids"
        case duplicateRecordIDs = "duplicate_record_ids"
    }
}
