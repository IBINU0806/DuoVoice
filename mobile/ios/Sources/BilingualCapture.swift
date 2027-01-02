import AVFoundation
import Speech

// Keep only the current utterance in memory. The audio tap is the sole writer.
// Try both selected locales sequentially: the device may only allow one speech task.
final class BilingualCapture {
    let recognizers: [SFSpeechRecognizer]
    private var frames = [AVAudioPCMBuffer]()
    private var duration = 0.0
    private var voice = 0.0
    private var silence = 0.0
    private var done = false
    var results = [(code: String, text: String, score: Float)]()
    var index = 0
    init?(_ a: String, _ b: String) {
        let pair = [a,b].compactMap { SFSpeechRecognizer(locale: Locale(identifier: $0)) }
        guard pair.count == 2, pair.allSatisfy({ $0.isAvailable && $0.supportsOnDeviceRecognition }) else { return nil }
        recognizers = pair
    }

    func append(_ buffer: AVAudioPCMBuffer) -> [AVAudioPCMBuffer]? {
        guard !done, let input = buffer.floatChannelData, buffer.frameLength > 0 else { return nil }
        let n = Int(buffer.frameLength)
        let seconds = Double(n) / buffer.format.sampleRate
        var power: Float = 0
        for i in 0..<n { power += input[0][i] * input[0][i] }
        if power / Float(n) > 0.000045 {
            voice += seconds
            silence = 0
        } else { silence += seconds }
        duration += seconds
        if let copy = AVAudioPCMBuffer(pcmFormat: buffer.format, frameCapacity: buffer.frameLength),
           let output = copy.floatChannelData {
            copy.frameLength = buffer.frameLength
            for channel in 0..<Int(buffer.format.channelCount) {
                output[channel].update(from: input[channel], count: n)
            }
            frames.append(copy)
        }
        if voice < 0.08 {
            while frames.count > 18 { frames.removeFirst() }
        }
        guard duration >= 12 || (voice >= 0.2 && silence >= 0.8) || (voice < 0.2 && duration >= 7) else { return nil }
        done = true
        return voice >= 0.2 ? frames : []
    }
}

extension WorkController {
    func startBilingual(_ a: String, _ b: String, _ ticket: Int) {
        guard let session = BilingualCapture(a,b) else {
            emit("error",recordingID,"liveMissing"); stopMic(); return
        }
        bilingual = session
        let engine = AVAudioEngine()
        do {
            let route = AVAudioSession.sharedInstance()
            try route.setCategory(.playAndRecord, mode:.default, options:.defaultToSpeaker)
            try route.setActive(true)
            let node = engine.inputNode
            let format = node.outputFormat(forBus: 0)
            guard format.sampleRate > 0, format.channelCount > 0, !format.isInterleaved,
                  format.commonFormat == .pcmFormatFloat32 else {
                try? route.setActive(false)
                emit("error",recordingID,"speech"); stopMic(); return
            }
            node.installTap(onBus: 0, bufferSize: 1024, format: format) { [weak self] buffer,_ in
                guard let samples = session.append(buffer) else { return }
                DispatchQueue.main.async {
                    guard let self = self, self.generation == ticket, self.bilingual === session else { return }
                    engine.stop()
                    if samples.isEmpty {
                        self.emit("error",self.recordingID,"unclear"); self.stopMic(); return
                    }
                    self.emit("processing",self.recordingID)
                    self.recognizePair(samples, session, ticket)
                }
            }
            audio = engine
            engine.prepare()
            try engine.start()
        } catch {
            emit("error",recordingID,"speech"); stopMic()
            try? AVAudioSession.sharedInstance().setActive(false)
        }
    }

    func recognizePair(_ samples: [AVAudioPCMBuffer], _ session: BilingualCapture, _ ticket: Int) {
        guard generation == ticket, bilingual === session else { return }
        let i = session.index
        if i == 2 {
            let ranked = session.results.sorted { $0.score > $1.score }
            let turn = recordingID
            stopMic()
            guard let best = ranked.first else { emit("error",turn,"unclear"); return }
            // Similar confidence is insufficient to speak on behalf of the user.
            if ranked.count == 1 || best.score - ranked[1].score > 0.035 {
                emit("detected",turn,best.code)
            }
            emit("heard",turn,best.text)
            return
        }
        let recognizer = session.recognizers[i]
        let request = SFSpeechAudioBufferRecognitionRequest()
        request.requiresOnDeviceRecognition = true
        request.shouldReportPartialResults = false
        speech = recognizer.recognitionTask(with: request) { [weak self] result, error in
            guard error != nil || result?.isFinal == true else { return }
            DispatchQueue.main.async {
                guard let self = self, self.generation == ticket,
                      self.bilingual === session, session.index == i else { return }
                if let transcription = result?.bestTranscription, !transcription.formattedString.isEmpty {
                    let parts = transcription.segments
                    let score = parts.reduce(Float(0)) { $0 + $1.confidence } / Float(max(1,parts.count))
                    session.results.append((String(recognizer.locale.identifier.prefix(2)),transcription.formattedString,score))
                }
                session.index += 1
                self.speech = nil
                self.recognizePair(samples,session,ticket)
            }
        }
        for frame in samples { request.append(frame) }
        request.endAudio()
    }
}
