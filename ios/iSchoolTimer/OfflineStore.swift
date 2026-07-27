import Foundation

actor OfflineStore {
    static let shared = OfflineStore()

    private let fileURL: URL
    private var records: [PendingFocusRecord] = []

    private init() {
        let directory = FileManager.default.urls(
            for: .applicationSupportDirectory,
            in: .userDomainMask
        )[0].appendingPathComponent("iSchoolTimer", isDirectory: true)
        try? FileManager.default.createDirectory(
            at: directory,
            withIntermediateDirectories: true
        )
        fileURL = directory.appendingPathComponent("pending-focus.json")
        if let data = try? Data(contentsOf: fileURL),
           let decoded = try? JSONDecoder.ischool.decode([PendingFocusRecord].self, from: data) {
            records = decoded
        }
    }

    func all() -> [PendingFocusRecord] { records }

    func append(_ record: PendingFocusRecord) throws {
        records.append(record)
        try persist()
    }

    func remove(ids: Set<String>) throws {
        records.removeAll { ids.contains($0.id) }
        try persist()
    }

    private func persist() throws {
        let data = try JSONEncoder.ischool.encode(records)
        try data.write(to: fileURL, options: .atomic)
    }
}

extension JSONEncoder {
    static var ischool: JSONEncoder {
        let encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .iso8601
        return encoder
    }
}

extension JSONDecoder {
    static var ischool: JSONDecoder {
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        return decoder
    }
}
