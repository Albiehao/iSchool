import Foundation

enum APIError: LocalizedError {
    case invalidServer
    case unauthorized
    case server(String)
    case invalidResponse

    var errorDescription: String? {
        switch self {
        case .invalidServer: "服务器地址无效"
        case .unauthorized: "登录已失效"
        case .server(let message): message
        case .invalidResponse: "服务器返回了无法识别的数据"
        }
    }
}

struct APIClient {
    let serverURL: URL
    let token: String?

    init(server: String, token: String? = nil) throws {
        var normalized = server.trimmingCharacters(in: .whitespacesAndNewlines)
        while normalized.hasSuffix("/") { normalized.removeLast() }
        guard let url = URL(string: normalized),
              ["http", "https"].contains(url.scheme?.lowercased() ?? ""),
              url.host != nil else {
            throw APIError.invalidServer
        }
        serverURL = url
        self.token = token
    }

    func health() async throws {
        let (_, response) = try await URLSession.shared.data(from: serverURL.appendingPathComponent("health"))
        guard (response as? HTTPURLResponse)?.statusCode == 200 else {
            throw APIError.invalidResponse
        }
    }

    func login(username: String, password: String) async throws -> LoginResponse {
        try await request(
            "api/v1/auth/password-login",
            method: "POST",
            body: ["username": username, "password": password]
        )
    }

    func subjects() async throws -> [Subject] {
        let envelope: APIEnvelope<SubjectList> = try await request("api/v1/mobile/subjects")
        return envelope.data.items
    }

    func stats() async throws -> Stats {
        let envelope: APIEnvelope<Stats> = try await request("api/v1/mobile/stats")
        return envelope.data
    }

    func analytics(days: Int = 14) async throws -> LearningAnalytics {
        let calendar = Calendar.current
        let end = Date()
        let start = calendar.date(byAdding: .day, value: -(max(days, 1) - 1), to: end) ?? end
        var components = URLComponents(
            url: serverURL.appendingPathComponent("api/v1/tasks/analytics"),
            resolvingAgainstBaseURL: false
        )
        components?.queryItems = [
            URLQueryItem(name: "from", value: DateFormatter.studyDate.string(from: start)),
            URLQueryItem(name: "to", value: DateFormatter.studyDate.string(from: end))
        ]
        guard let url = components?.url else { throw APIError.invalidServer }
        let envelope: APIEnvelope<LearningAnalytics> = try await request(url: url)
        return envelope.data
    }

    func sync(_ records: [PendingFocusRecord]) async throws -> Set<String> {
        guard !records.isEmpty else { return [] }
        let body = SyncBatchRequest(records: records.map {
            SyncRecord(
                recordID: $0.id,
                subjectID: $0.subjectID,
                focusSeconds: $0.focusSeconds,
                date: $0.date
            )
        })
        let envelope: APIEnvelope<BatchSyncData> = try await request(
            "api/v1/mobile/sync/batch",
            method: "POST",
            body: body
        )
        return Set(envelope.data.acceptedRecordIDs + envelope.data.duplicateRecordIDs)
    }

    private func request<Response: Decodable>(
        _ path: String,
        method: String = "GET"
    ) async throws -> Response {
        try await request(path, method: method, bodyData: nil)
    }

    private func request<Response: Decodable, Body: Encodable>(
        _ path: String,
        method: String,
        body: Body
    ) async throws -> Response {
        try await request(path, method: method, bodyData: JSONEncoder.ischool.encode(body))
    }

    private func request<Response: Decodable>(
        _ path: String,
        method: String,
        body: [String: String]
    ) async throws -> Response {
        try await request(path, method: method, bodyData: JSONSerialization.data(withJSONObject: body))
    }

    private func request<Response: Decodable>(
        _ path: String,
        method: String,
        bodyData: Data?
    ) async throws -> Response {
        try await request(
            url: serverURL.appendingPathComponent(path),
            method: method,
            bodyData: bodyData
        )
    }

    private func request<Response: Decodable>(
        url: URL,
        method: String = "GET",
        bodyData: Data? = nil
    ) async throws -> Response {
        var request = URLRequest(url: url)
        request.httpMethod = method
        request.timeoutInterval = 15
        request.httpBody = bodyData
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        if let token {
            request.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
        }
        let (data, response) = try await URLSession.shared.data(for: request)
        guard let http = response as? HTTPURLResponse else { throw APIError.invalidResponse }
        if http.statusCode == 401 { throw APIError.unauthorized }
        guard (200..<300).contains(http.statusCode) else {
            let detail = (try? JSONSerialization.jsonObject(with: data) as? [String: Any])?["detail"] as? String
            throw APIError.server(detail ?? "服务器请求失败（\(http.statusCode)）")
        }
        do {
            return try JSONDecoder.ischool.decode(Response.self, from: data)
        } catch {
            throw APIError.invalidResponse
        }
    }
}
