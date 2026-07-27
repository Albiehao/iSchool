import Foundation
import Network

@MainActor
final class SessionStore: ObservableObject {
    @Published private(set) var user: UserInfo?
    @Published private(set) var token: String?
    @Published var server = KeychainStore.get("server") ?? "http://192.168.1.180:8080"
    @Published private(set) var subjects: [Subject] = []
    @Published private(set) var stats: Stats?
    @Published private(set) var analytics: LearningAnalytics?
    @Published private(set) var analyticsDays = 14
    @Published private(set) var pendingCount = 0
    @Published private(set) var isOnline = true
    @Published var errorMessage: String?

    private let monitor = NWPathMonitor()
    private let monitorQueue = DispatchQueue(label: "cn.albie.ischool.timer.network")
    private var isRefreshingToken = false

    init() {
        monitor.pathUpdateHandler = { [weak self] path in
            Task { @MainActor in
                let online = path.status == .satisfied
                self?.isOnline = online
                if online { await self?.syncPending() }
            }
        }
        monitor.start(queue: monitorQueue)
    }

    var isLoggedIn: Bool { token != nil && user != nil }

    func login(server: String, username: String, password: String) async {
        do {
            let client = try APIClient(server: server)
            try await client.health()
            let response = try await client.login(username: username, password: password)
            self.server = client.serverURL.absoluteString
            token = response.accessToken
            user = response.user
            saveCredentials(username: username, password: password, response: response)
            await refresh()
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func restoreSession() async {
        pendingCount = await OfflineStore.shared.all().count
        guard let savedToken = KeychainStore.get("token"),
              let userData = KeychainStore.get("user")?.data(using: .utf8),
              let savedUser = try? JSONDecoder.ischool.decode(UserInfo.self, from: userData) else {
            return
        }
        token = savedToken
        user = savedUser
        await refresh()
    }

    func refresh() async {
        guard isLoggedIn else { return }
        do {
            try await loadRemoteData()
            await syncPending()
        } catch APIError.unauthorized {
            await reauthenticate()
        } catch {
            isOnline = false
            errorMessage = "服务器暂时不可用，计时数据会保存在本机"
        }
    }

    func saveFocus(subject: Subject, seconds: Int) async {
        guard seconds > 0 else { return }
        let record = PendingFocusRecord(
            id: UUID().uuidString.lowercased(),
            subjectID: subject.id,
            subjectName: subject.name,
            focusSeconds: seconds,
            date: DateFormatter.studyDate.string(from: Date()),
            createdAt: Date()
        )
        do {
            try await OfflineStore.shared.append(record)
            pendingCount = await OfflineStore.shared.all().count
            await syncPending()
        } catch {
            errorMessage = "无法保存本地计时记录"
        }
    }

    func syncPending() async {
        guard isLoggedIn else { return }
        let records = await OfflineStore.shared.all()
        pendingCount = records.count
        guard !records.isEmpty else { return }
        do {
            let acknowledged = try await authenticatedClient().sync(records)
            try await OfflineStore.shared.remove(ids: acknowledged)
            pendingCount = await OfflineStore.shared.all().count
            isOnline = true
            stats = try await authenticatedClient().stats()
            analytics = try await authenticatedClient().analytics(days: analyticsDays)
        } catch APIError.unauthorized {
            await reauthenticate()
        } catch {
            isOnline = false
        }
    }

    func logout() {
        ["server", "username", "password", "token", "user"].forEach(KeychainStore.delete)
        token = nil
        user = nil
        subjects = []
        stats = nil
        analytics = nil
    }

    func loadAnalytics(days: Int) async {
        guard isLoggedIn else { return }
        analyticsDays = days
        do {
            analytics = try await authenticatedClient().analytics(days: days)
            isOnline = true
        } catch APIError.unauthorized {
            await reauthenticate()
        } catch {
            isOnline = false
        }
    }

    private func loadRemoteData() async throws {
        async let loadedSubjects = authenticatedClient().subjects()
        async let loadedStats = authenticatedClient().stats()
        async let loadedAnalytics = authenticatedClient().analytics(days: analyticsDays)
        subjects = try await loadedSubjects
        stats = try await loadedStats
        analytics = try await loadedAnalytics
        isOnline = true
    }

    private func reauthenticate() async {
        guard !isRefreshingToken,
              let username = KeychainStore.get("username"),
              let password = KeychainStore.get("password") else {
            logout()
            return
        }
        isRefreshingToken = true
        defer { isRefreshingToken = false }
        do {
            let response = try await APIClient(server: server).login(
                username: username,
                password: password
            )
            token = response.accessToken
            user = response.user
            saveCredentials(username: username, password: password, response: response)
            try await loadRemoteData()
            await syncPending()
        } catch {
            errorMessage = "登录已失效，请检查服务器或重新登录"
        }
    }

    private func authenticatedClient() throws -> APIClient {
        try APIClient(server: server, token: token)
    }

    private func saveCredentials(username: String, password: String, response: LoginResponse) {
        KeychainStore.set(server, for: "server")
        KeychainStore.set(username, for: "username")
        KeychainStore.set(password, for: "password")
        KeychainStore.set(response.accessToken, for: "token")
        if let data = try? JSONEncoder.ischool.encode(response.user),
           let json = String(data: data, encoding: .utf8) {
            KeychainStore.set(json, for: "user")
        }
    }
}

extension DateFormatter {
    static let studyDate: DateFormatter = {
        let formatter = DateFormatter()
        formatter.calendar = Calendar(identifier: .gregorian)
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.dateFormat = "yyyy-MM-dd"
        return formatter
    }()
}
