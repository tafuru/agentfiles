// The controller issues one private ticket per transfer. Never print a key or
// accept a URL, launch a process, or read any parameters from the model.
import Foundation
import CryptoKit
import Security

struct Ticket: Decodable {
    let pid: Int32
    let expires, amount: Int
    let auth, body, month, endpoint, service, account: String
}

struct Ledger: Decodable {
    let month, pending: String
    let held: Int
    let used: [String]
}

func hash(_ data: Data) -> String {
    SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
}

func require(_ ok: Bool) {
    if !ok { exit(1) }
}

func openPrivate(_ path: String) -> Int32 {
    let fd = open(path, O_RDONLY | O_NOFOLLOW | O_NONBLOCK)
    var info = stat()
    require(fd >= 0 && fstat(fd, &info) == 0 && info.st_uid == getuid()
            && info.st_mode & 0o077 == 0 && info.st_mode & S_IFMT == S_IFREG
            && info.st_nlink == 1 && info.st_size <= 1_048_576)
    return fd
}

func readPrivate(_ path: String) -> Data {
    let file = FileHandle(fileDescriptor: openPrivate(path), closeOnDealloc: true)
    return file.readDataToEndOfFile()
}

#if SYNTHETIC
let root = CommandLine.arguments[1]
let mode = CommandLine.arguments.count == 3 ? CommandLine.arguments[2] : "ok"

func mark(_ name: String) {
    require(FileManager.default.createFile(atPath: root + "/" + name, contents: nil))
}

func pauseAt(_ phase: String) {
    if mode != phase { return }
    mark(phase)
    for _ in 0..<800 {
        if access(root + "/proceed", F_OK) == 0 { return }
        usleep(10000)
    }
    exit(5)
}

#else
let root = FileManager.default.homeDirectoryForCurrentUser.path + "/.local/state/agentfiles/behavioral"
#endif
let dir = root + "/usage/"
let path = dir + "ticket"
let raw = readPrivate(path)
guard let ticket = try? JSONDecoder().decode(Ticket.self, from: raw) else { exit(1) }
let month = DateFormatter()
month.locale = Locale(identifier: "en_US_POSIX")
month.timeZone = TimeZone(secondsFromGMT: 0)
month.dateFormat = "yyyy-MM"

func authorized() -> Bool {
    guard ticket.pid == getppid(), ticket.pid > 1,
          ticket.month == month.string(from: Date()),
          ticket.expires > Int(Date().timeIntervalSince1970),
          let data = try? JSONDecoder().decode(Ledger.self, from: readPrivate(dir + ticket.month + ".json"))
    else { return false }
    return readPrivate(dir + "active") == Data(ticket.auth.utf8)
        && data.pending == hash(raw) && data.used.contains(ticket.auth)
        && data.month == ticket.month && ticket.amount >= 0 && data.held >= ticket.amount
}

var input = Data()
while true {
    let part = FileHandle.standardInput.readData(ofLength: 65_536)
    if part.isEmpty { break }
    require(input.count + part.count <= 1_048_576)
    input.append(part)
}
require(ticket.body == hash(input))
require(["count", "generate"].contains(ticket.endpoint))

// A restarted broker must not replace this ticket between the check and unlink.
let dispatchLock = openPrivate(dir + "dispatch.lock")
require(flock(dispatchLock, LOCK_EX | LOCK_NB) == 0)
require(authorized() && readPrivate(path) == raw)
#if SYNTHETIC
pauseAt("consume")
#endif
require(unlink(path) == 0)
require(flock(dispatchLock, LOCK_UN) == 0)

final class Receiver: NSObject, URLSessionDataDelegate, @unchecked Sendable {
    // URLSession serializes these delegate callbacks.
    var data = Data()
    let done = DispatchSemaphore(value: 0)
    var status: Int?
    var oversized = false

    func urlSession(_ session: URLSession, task: URLSessionTask,
                    willPerformHTTPRedirection response: HTTPURLResponse, newRequest: URLRequest,
                    completionHandler: @escaping (URLRequest?) -> Void) {
        completionHandler(nil)
    }

    func urlSession(_ session: URLSession, dataTask: URLSessionDataTask, didReceive part: Data) {
        guard data.count + part.count <= 1_048_576 else {
            oversized = true
            dataTask.cancel()
            return
        }
        data.append(part)
    }

    func urlSession(_ session: URLSession, task: URLSessionTask, didCompleteWithError error: Error?) {
        if error == nil { status = (task.response as? HTTPURLResponse)?.statusCode }
        done.signal()
    }
}

#if SYNTHETIC
// The test-only build cannot consult Keychain or use a routable URL.
let scheme = "fixture"
mark("lookup")
let found = mode != "keychain"
let testToken = "sk" + "-synthetic-placeholder"
let candidate: Data? = Data((mode == "format" ? "invalid" : testToken).utf8)
if mode == "expire" {
    while Int(Date().timeIntervalSince1970) < ticket.expires { usleep(10000) }
}
if mode == "pause" {
    FileHandle.standardOutput.write(Data("lookup".utf8))
    for _ in 0..<200 where access(dir + "active", F_OK) == 0 { usleep(10000) }
}

final class Fake: URLProtocol, @unchecked Sendable {
    override class func canInit(with request: URLRequest) -> Bool { true }
    override class func canonicalRequest(for request: URLRequest) -> URLRequest { request }
    override func stopLoading() {}
    override func startLoading() {
        guard let url = request.url, url.scheme == scheme, url.host == "api.openai.com",
              request.httpMethod == "POST",
              request.value(forHTTPHeaderField: "Authorization") == "Bearer " + testToken else { exit(4) }
        let fd = open(root + "/received", O_CREAT | O_WRONLY | O_APPEND, 0o600)
        require(fd >= 0)
        let log = FileHandle(fileDescriptor: fd, closeOnDealloc: true)
        log.write(Data(url.path.utf8))
        if mode == "timeout" {
            client?.urlProtocol(self, didFailWithError: URLError(.timedOut))
            return
        }
        let status = mode == "redirect" ? 307 : Int(mode) ?? 200
        let reply = HTTPURLResponse(url: url, statusCode: status, httpVersion: "HTTP/1.1",
                                    headerFields: ["Location": "fixture://other.invalid/"])!
        client?.urlProtocol(self, didReceive: reply, cacheStoragePolicy: .notAllowed)
        let normal = mode == "echo" ? Data(testToken.utf8) : Data((status == 200 ? "synthetic" : "private-body").utf8)
        let body = mode == "large" ? Data(repeating: 65, count: 1_048_577) : normal
        client?.urlProtocol(self, didLoad: body)
        client?.urlProtocolDidFinishLoading(self)
    }
}
#else
let scheme = "https"
let query: [String: Any] = [
    kSecClass as String: kSecClassGenericPassword,
    kSecAttrService as String: ticket.service,
    kSecAttrAccount as String: ticket.account,
    kSecReturnData as String: true,
    kSecMatchLimit as String: kSecMatchLimitOne
]
var item: CFTypeRef?
let found = SecItemCopyMatching(query as CFDictionary, &item) == errSecSuccess
let candidate = item as? Data
#endif
// The broker maps these fixed exits to private reasons. Only a safe 200 has output.
guard found else { exit(2) }
guard let bytes = candidate, let token = String(data: bytes, encoding: .utf8),
      token.hasPrefix("sk-"), (20...1024).contains(bytes.count),
      bytes.allSatisfy({ (33...126).contains($0) }) else { exit(10) }

let suffix = ticket.endpoint == "count" ? "/input_tokens" : ""
let config = URLSessionConfiguration.ephemeral
#if SYNTHETIC
config.protocolClasses = [Fake.self]
#endif
config.urlCache = nil
config.httpCookieStorage = nil
config.urlCredentialStorage = nil
config.httpShouldSetCookies = false
config.connectionProxyDictionary = [:]
config.timeoutIntervalForResource = 90
let receiver = Receiver()
let session = URLSession(configuration: config, delegate: receiver, delegateQueue: nil)
var request = URLRequest(url: URL(string: scheme + "://api.openai.com/v1/responses" + suffix)!)
request.httpMethod = "POST"
request.httpBody = input
request.setValue("Bearer " + token, forHTTPHeaderField: "Authorization")
request.setValue("application/json", forHTTPHeaderField: "Content-Type")
let task = session.dataTask(with: request)
#if SYNTHETIC
if mode == "redirect" {
    // Custom URL protocols deliver a 307 as a plain response. Exercise the
    // redirect callback separately to catch a policy that follows Location.
    let reply = HTTPURLResponse(url: request.url!, statusCode: 307, httpVersion: "HTTP/1.1",
                                headerFields: ["Location": "fixture://other.invalid/"])!
    let next = URLRequest(url: URL(string: "fixture://other.invalid/")!)
    let declined = DispatchSemaphore(value: 0)
    receiver.urlSession(session, task: task, willPerformHTTPRedirection: reply, newRequest: next) {
        require($0 == nil)
        declined.signal()
    }
    require(declined.wait(timeout: .now() + 1) == .success)
}
#endif

// Serialize final authorization and dispatch with lease revocation and restart.
// Release before waiting for a response. A submitted task can incur a charge.
#if SYNTHETIC
pauseAt("before")
#endif
require(flock(dispatchLock, LOCK_EX | LOCK_NB) == 0)
require(authorized())
#if SYNTHETIC
pauseAt("checked")
mark("calling")
#endif
task.resume()
#if SYNTHETIC
mark("resumed")
#endif
require(close(dispatchLock) == 0)
guard receiver.done.wait(timeout: .now() + 90) == .success else { exit(3) }
if receiver.oversized { exit(15) }
switch receiver.status {
case 200: break
case 401: exit(11)
case 403: exit(12)
case 429: exit(13)
case nil: exit(3)
default: exit(14)
}
guard receiver.data.range(of: bytes) == nil else { exit(3) }
FileHandle.standardOutput.write(receiver.data)
