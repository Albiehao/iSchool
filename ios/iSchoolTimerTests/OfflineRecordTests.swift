import XCTest
@testable import iSchoolTimer

final class OfflineRecordTests: XCTestCase {
    func testSyncRecordUsesServerFieldNames() throws {
        let record = SyncRecord(
            recordID: "record-1",
            subjectID: "subject-1",
            focusSeconds: 125,
            date: "2026-07-27"
        )
        let object = try XCTUnwrap(
            JSONSerialization.jsonObject(with: JSONEncoder().encode(record)) as? [String: Any]
        )
        XCTAssertEqual(object["record_id"] as? String, "record-1")
        XCTAssertEqual(object["subject_id"] as? String, "subject-1")
        XCTAssertEqual(object["focus_seconds"] as? Int, 125)
    }
}
