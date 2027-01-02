import UIKit
import WebKit
import AVFoundation
import Speech
import CoreLocation
import NearbyConnections
import MLKitTranslate
import MLKitCommon

@main
final class App: UIResponder, UIApplicationDelegate {
    var window: UIWindow?
    func application(_ application: UIApplication, didFinishLaunchingWithOptions options:
                     [UIApplication.LaunchOptionsKey: Any]?) -> Bool {
        let w = UIWindow(frame: UIScreen.main.bounds)
        w.rootViewController = WorkController()
        window = w
        w.makeKeyAndVisible()
        return true
    }
}

final class WorkController: UIViewController, WKScriptMessageHandler, WKNavigationDelegate,
    AdvertiserDelegate, DiscovererDelegate, ConnectionManagerDelegate, AVSpeechSynthesizerDelegate {
    let page: WKWebView = {
        let configuration = WKWebViewConfiguration()
        configuration.websiteDataStore = .nonPersistent()
        return WKWebView(frame: .zero, configuration: configuration)
    }()
    let speaker = AVSpeechSynthesizer()
    let location = CLLocationManager()
    var hub: ConnectionManager?
    var advertiser: Advertiser?
    var finder: Discoverer?
    var requestID: String?
    var pending = [String: (Bool) -> Void]()
    var approved = Set<String>()
    var peers = Set<String>()
    var limit = 1
    var speech: SFSpeechRecognitionTask?
    var audio: AVAudioEngine?
    var captureRequest: SFSpeechAudioBufferRecognitionRequest?
    var recordingID = ""
    var speechTurns: [ObjectIdentifier:String] = [:]
    var bilingual: BilingualCapture?
    var generation = 0
    var engines = [String: Translator]()
    var recentPairs = [String]()
    func releaseEngines() {
        recentPairs.removeAll()
        engines.removeAll()
    }
    var removingModel = false
    var translationsInFlight = 0

    override func didReceiveMemoryWarning() {
        super.didReceiveMemoryWarning()
        releaseEngines()
    }
    override func viewDidLoad() {
        super.viewDidLoad()
        speaker.delegate = self
        view.backgroundColor = .systemBackground
        page.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(page)
        let bounds = view.safeAreaLayoutGuide
        NSLayoutConstraint.activate([page.topAnchor.constraint(equalTo: bounds.topAnchor),
            page.bottomAnchor.constraint(equalTo: bounds.bottomAnchor),
            page.leadingAnchor.constraint(equalTo: bounds.leadingAnchor),
            page.trailingAnchor.constraint(equalTo: bounds.trailingAnchor)])
        page.navigationDelegate = self
        page.configuration.userContentController.add(self, name: "bridge")
        if let url = Bundle.main.url(forResource: "index", withExtension: "html", subdirectory: "web") {
            page.loadFileURL(url, allowingReadAccessTo: url.deletingLastPathComponent())
        }
        NotificationCenter.default.addObserver(self, selector: #selector(background),
            name: UIApplication.didEnterBackgroundNotification, object: nil)
        NotificationCenter.default.addObserver(self, selector: #selector(routeChanged(_:)),
            name: AVAudioSession.routeChangeNotification, object: nil)
        NotificationCenter.default.addObserver(self, selector: #selector(interrupted),
            name: AVAudioSession.interruptionNotification, object: nil)
    }
    #if DEBUG && targetEnvironment(simulator)
    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        checkSimulatorUI()
    }
    #endif
    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        decisionHandler(action.request.url?.isFileURL == true ? .allow : .cancel)
    }
    func emit(_ kind: String, _ id: String = "", _ value: String = "") {
        DispatchQueue.main.async {
            self.page.callAsyncJavaScript("if(window.ov){window.ov(kind,id,value)}",
                arguments: ["kind":kind,"id":id,"value":value], in: nil, in: .page, completionHandler: nil)
        }
    }
    func fail(_ code: String) { emit("error","",code) }
    func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage) {
        guard message.frameInfo.isMainFrame, let m = message.body as? [String:String],
              let id = m["id"], let v = m["value"] else { return }
        switch m["op"] {
        case "start": start(v)
        case "connect":
            guard requestID == nil else { return }
            requestID = id
            guard let discovery = finder else { emit("gone",id); return }
            discovery.requestConnection(to: id, using: Data("OV1".utf8)) { [weak self, weak discovery] e in
                guard e != nil, let self = self, let discovery = discovery,
                      self.finder === discovery, self.requestID == id, !self.peers.contains(id) else { return }
                self.requestID = nil
                self.emit("gone",id)
                self.fail("radio")
            }
        case "accept":
            if let complete = pending.removeValue(forKey: id) {
                approved.insert(id)
                complete(true)
            }
        case "reject":
            pending.removeValue(forKey: id)?(false)
            emit("gone",id)
        case "send":
            guard peers.contains(id), v.utf8.count <= 4096 else { return }
            _ = hub?.send(Data(v.utf8), to: [id]) { [weak self] e in
                if e != nil { self?.fail("send") }
            }
        case "stop": closeRoom()
        case "speak":
            guard audio == nil, let voice = AVSpeechSynthesisVoice(language: id) else {
                emit("error",m["turn"] ?? "","voice"); return
            }
            let line = AVSpeechUtterance(string: v)
            if let turn = m["turn"] { speechTurns[ObjectIdentifier(line)] = turn }
            line.voice = voice
            if m["rate"] == "slow" { line.rate = AVSpeechUtteranceDefaultSpeechRate * 0.72 }
            speaker.stopSpeaking(at: .immediate)
            speaker.speak(line)
        case "quiet": speaker.stopSpeaking(at: .immediate)
        case "copy":
            UIPasteboard.general.setItems([["public.utf8-plain-text":v]], options:[.localOnly:true])
            emit("copied",id)
        case "mic":
            if m["live"] == "1" { UIApplication.shared.isIdleTimerDisabled = true }
            listen(id,v,m["live"] == "1" && (m["force"] ?? "").isEmpty ? m["detect"] : nil)
        case "finishMic":
            guard v == recordingID else { return }
            if captureRequest == nil { stopMic(); emit("cancelled"); return }
            finishMic()
        case "cancel":
            if hub == nil { UIApplication.shared.isIdleTimerDisabled = false }
            stopMic()
        case "audioStatus":
            let locales = ["vi-VN","en-US","ko-KR","zh-CN"]
            let voices = locales.filter { AVSpeechSynthesisVoice(language: $0) != nil }
            let supported = locales.filter {
                SFSpeechRecognizer(locale: Locale(identifier: $0))?.supportsOnDeviceRecognition == true
            }
            let state: [String:Any] = ["voices": voices.map { String($0.prefix(2)) },
                "engine": !supported.isEmpty, "recognition": supported.map { String($0.prefix(2)) }]
            let data = try? JSONSerialization.data(withJSONObject: state)
            emit("audioStatus", id, data.flatMap { String(data: $0, encoding: .utf8) } ?? "")
        case "models":
            let stored = ModelManager.modelManager().downloadedTranslateModels
            let installed = ["vi","ko","zh"].filter { code in
                stored.contains(TranslateRemoteModel.translateRemoteModel(language: TranslateLanguage(rawValue: code)))
            }
            emit("models",id,installed.joined(separator: ","))
        case "removeModel":
            guard !removingModel, translationsInFlight == 0, ["vi","ko","zh"].contains(id)
                else { emit("removed",id,"failed"); return }
            removingModel = true
            releaseEngines()
            let model = TranslateRemoteModel.translateRemoteModel(language: TranslateLanguage(rawValue: id))
            ModelManager.modelManager().deleteDownloadedModel(model) { [weak self] error in
                DispatchQueue.main.async {
                    self?.removingModel = false
                    self?.emit("removed",id,error == nil ? "ok" : "failed")
                }
            }
        case "translate":
            guard !removingModel else { emit("unavailable",id); return }
            guard let src = m["src"], let dst = m["dst"] else { return }
            let key = src + dst
            let options = TranslatorOptions(sourceLanguage: TranslateLanguage(rawValue: src),
                                            targetLanguage: TranslateLanguage(rawValue: dst))
            let engine = engines[key] ?? Translator.translator(options: options)
            if !id.hasPrefix("pack-") {
                recentPairs.removeAll { $0 == key }
                recentPairs.append(key)
                engines[key] = engine
                if recentPairs.count > 2 { engines.removeValue(forKey: recentPairs.removeFirst()) }
            }
            translationsInFlight += 1
            let finish: (String?) -> Void = { [weak self] value in
                DispatchQueue.main.async {
                    self?.translationsInFlight -= 1
                    if let text = value, !text.isEmpty { self?.emit("translated",id,text) }
                    else { self?.emit("unavailable",id) }
                }
            }
            let conditions = ModelDownloadConditions(allowsCellularAccess: false, allowsBackgroundDownloading: false)
            engine.translate(v) { first, _ in
                guard first == nil, id.hasPrefix("pack-") else { finish(first); return }
                engine.downloadModelIfNeeded(with: conditions) { error in
                    guard error == nil else { finish(nil); return }
                    engine.translate(v) { text, _ in finish(text) }
                }
            }
        default: break
        }
    }
    func start(_ name: String) {
        closeRoom()
        UIApplication.shared.isIdleTimerDisabled = true
        location.requestWhenInUseAuthorization()
        let manager = ConnectionManager(serviceID: "app.onevoice.work", strategy: .star)
        manager.delegate = self
        hub = manager
        let report: (Error?) -> Void = { [weak self] error in
            if error != nil { self?.fail("radio") }
        }
        if name.isEmpty {
            finder = Discoverer(connectionManager: manager)
            finder?.delegate = self
            finder?.startDiscovery(completionHandler: report)
        } else {
            limit = name.hasPrefix("OV1-P-") ? 1 : 30
            advertiser = Advertiser(connectionManager: manager)
            advertiser?.delegate = self
            advertiser?.startAdvertising(using: Data(name.utf8), completionHandler: report)
        }
    }
    @objc func background() {
        if hub != nil { emit("closed") }
        closeRoom()
        emit("suspended")
    }
    @objc func routeChanged(_ note: Notification) {
        guard let value = note.userInfo?[AVAudioSessionRouteChangeReasonKey] as? UInt,
              let reason = AVAudioSession.RouteChangeReason(rawValue: value),
              reason == .oldDeviceUnavailable || reason == .newDeviceAvailable ||
              reason == .routeConfigurationChange else { return }
        interrupted()
    }
    @objc func interrupted() {
        DispatchQueue.main.async {
            self.stopMic()
            self.speaker.stopSpeaking(at: .immediate)
            self.emit("interrupted")
        }
    }
    func closeRoom() {
        releaseEngines()
        stopMic()
        speaker.stopSpeaking(at: .immediate)
        advertiser?.stopAdvertising()
        finder?.stopDiscovery()
        for action in pending.values { action(false) }
        for id in approved.union(peers) { hub?.disconnect(from: id) }
        pending.removeAll()
        approved.removeAll()
        peers.removeAll()
        hub = nil
        finder = nil
        advertiser = nil
        requestID = nil
        UIApplication.shared.isIdleTimerDisabled = false
    }
    func discoverer(_ d: Discoverer, didFind id: EndpointID, with context: Data) {
        if finder === d, let name = String(data: context, encoding: .utf8) { emit("found",id,name) }
    }
    func discoverer(_ d: Discoverer, didLose id: EndpointID) {
        if finder === d { emit("lost",id) }
    }
    func advertiser(_ a: Advertiser, didReceiveConnectionRequestFrom id: EndpointID,
                    with context: Data, connectionRequestHandler: @escaping (Bool) -> Void) {
        connectionRequestHandler(a === advertiser && context == Data("OV1".utf8)
            && peers.count + pending.count + approved.count < limit)
    }
    func connectionManager(_ manager: ConnectionManager, didReceive code: String,
                           from id: EndpointID, verificationHandler: @escaping (Bool) -> Void) {
        guard manager === hub, !code.isEmpty, finder == nil || requestID == id
            else { verificationHandler(false); return }
        pending[id] = verificationHandler
        emit("verify",id,code)
    }
    func connectionManager(_ manager: ConnectionManager, didChangeTo state: ConnectionState,
                           for id: EndpointID) {
        guard manager === hub else { return }
        switch state {
        case .connecting: break
        case .connected:
            guard approved.remove(id) != nil, peers.count < limit else { manager.disconnect(from:id); return }
            finder?.stopDiscovery()
            peers.insert(id)
            emit("connected",id)
        case .disconnected, .rejected:
            peers.remove(id)
            pending.removeValue(forKey:id)
            approved.remove(id)
            if requestID == id { requestID = nil }
            emit("gone",id)
        @unknown default: break
        }
    }
    func connectionManager(_ manager: ConnectionManager, didReceive data: Data,
                           withID payload: PayloadID, from id: EndpointID) {
        if manager === hub, peers.contains(id), data.count <= 4096, let v = String(data:data,encoding:.utf8) {
            emit("packet",id,v)
        }
    }
    func connectionManager(_ manager: ConnectionManager, didReceive stream: InputStream,
                           withID payload: PayloadID, from id: EndpointID, cancellationToken token: CancellationToken) {
        token.cancel()
    }
    func connectionManager(_ manager: ConnectionManager, didStartReceivingResourceWithID payload: PayloadID,
                           from id: EndpointID, at localURL: URL, withName name: String, cancellationToken token: CancellationToken) {
        token.cancel()
    }
    func connectionManager(_ manager: ConnectionManager, didReceiveTransferUpdate update: TransferUpdate,
                           from id: EndpointID, forPayload payload: PayloadID) {}

    func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didStart utterance: AVSpeechUtterance) {
        emit("speaking",speechTurns[ObjectIdentifier(utterance)] ?? "")
    }
    func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didFinish utterance: AVSpeechUtterance) {
        emit("spoken",speechTurns.removeValue(forKey: ObjectIdentifier(utterance)) ?? "")
    }
    func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didCancel utterance: AVSpeechUtterance) {
        emit("spoken",speechTurns.removeValue(forKey: ObjectIdentifier(utterance)) ?? "")
    }
    func finishMic() {
        audio?.stop()
        captureRequest?.endAudio()
        captureRequest = nil
    }
    func stopMic() {
        bilingual = nil
        recordingID = ""
        captureRequest = nil
        generation += 1
        speech?.cancel()
        speech = nil
        if let engine = audio {
            engine.stop()
            engine.inputNode.removeTap(onBus:0)
            audio = nil
            try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
        }
    }
    func listen(_ lang: String, _ turn: String, _ other: String?) {
        stopMic()
        recordingID = turn
        speaker.stopSpeaking(at:.immediate)
        let ticket = generation
        SFSpeechRecognizer.requestAuthorization { status in
            guard status == .authorized else { self.emit("error",turn,"permission"); return }
            AVAudioSession.sharedInstance().requestRecordPermission { ok in
                DispatchQueue.main.async {
                    guard ticket == self.generation else { return }
                    guard ok else { self.fail("permission"); return }
                    if let second = other {
                        self.startBilingual(lang, second, ticket)
                    } else { self.capture(lang, ticket) }
                }
            }
        }
    }
    func capture(_ lang: String, _ ticket: Int) {
        guard let r = SFSpeechRecognizer(locale: Locale(identifier:lang)),
              r.isAvailable, r.supportsOnDeviceRecognition else { fail("speech"); return }
        let input = SFSpeechAudioBufferRecognitionRequest()
        input.requiresOnDeviceRecognition = true
        input.shouldReportPartialResults = false
        let engine = AVAudioEngine()
        do {
            let session = AVAudioSession.sharedInstance()
            try session.setCategory(.playAndRecord, mode:.default, options:.defaultToSpeaker)
            try session.setActive(true)
            let node = engine.inputNode
            let format = node.outputFormat(forBus:0)
            guard format.channelCount > 0, format.sampleRate > 0 else {
                try? session.setActive(false)
                fail("speech");return
            }
            node.installTap(onBus:0, bufferSize:1024, format:format) { buf,_ in input.append(buf) }
            captureRequest = input
            audio = engine
            try engine.start()
            speech = r.recognitionTask(with:input) { result,error in
                DispatchQueue.main.async {
                    guard self.generation == ticket else { return }
                    if let result = result, result.isFinal {
                        self.emit("heard",self.recordingID,result.bestTranscription.formattedString)
                        self.stopMic()
                    } else if error != nil { self.stopMic(); self.fail("speech") }
                }
            }
            DispatchQueue.main.asyncAfter(deadline:.now()+8) {
                guard self.generation == ticket else { return }
                self.finishMic()
            }
            DispatchQueue.main.asyncAfter(deadline:.now()+14) {
                if self.generation == ticket { self.stopMic(); self.fail("speech") }
            }
        } catch { stopMic(); fail("speech") }
    }
}
