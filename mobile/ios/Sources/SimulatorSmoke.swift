#if DEBUG && targetEnvironment(simulator)
import Foundation
import WebKit

extension WorkController {
    // The CI launcher requests this check only in a disposable simulator.
    func checkSimulatorUI() {
        guard ProcessInfo.processInfo.arguments.contains("--onevoice-smoke") else { return }
        let script = #"""
        if (!window.webkit?.messageHandlers?.bridge || typeof ov !== 'function')
            throw Error('WebView or bridge unavailable');
        // A real native round trip. Listing installed models does not download any.
        await new Promise((resolve, reject) => {
            const original = window.ov;
            const timer = setTimeout(() => reject(Error('models timeout')), 8000);
            window.ov = (type, id, value) => {
                if (type === 'models' && id === 'ios-smoke') {
                    clearTimeout(timer);
                    window.ov = original;
                    resolve();
                } else original(type, id, value);
            };
            post('models', 'ios-smoke');
        });
        document.querySelector('[data-mode=local]').click();
        $('auto').checked = false;
        let count = 0;
        for (const src of ['vi', 'en', 'ko', 'zh']) {
            language(src);
            for (const dst of ['vi', 'en', 'ko', 'zh']) {
                if (dst === src) continue;
                $('dst').value = dst;
                $('phrases').firstElementChild.click();
                $('send').click();
                const row = document.querySelector('.card');
                if (row.dataset.origin !== 'preset' || row.querySelector('b').textContent !== WORDS[0][dst])
                    throw Error('Preset failed ' + src + dst);
                count++;
            }
        }
        language('vi');
        $('dst').value='en';
        const nativePost=post;
        post=(op,...args)=>{if(op!=='mic')nativePost(op,...args)};
        // This simulator test supplies transcripts and uses built-in phrases, without downloads.
        livePacks=new Set(['vi','ko','zh']);
        $('live').click();
        for(const source of ['vi','en']){
            const speechTicket=recording.ticket;
            ov('detected',speechTicket,source);
            ov('heard',speechTicket,WORDS[0][source]);
            const expected=WORDS[0][source==='vi'?'en':'vi'];
            if(document.querySelector('.card b').textContent!==expected)throw Error('Incorrect automatic direction');
            await new Promise(done=>setTimeout(done,600));
            if(!recording||recording.ticket===speechTicket)throw Error('No next turn');
        }
        $('live').click();
        post=nativePost;
        $('phraseSearch').value = 'toi chua hieu';
        $('phraseSearch').oninput();
        if ($('phrases').childElementCount !== 1) throw Error('Search failed');
        $('dst').value = 'ko';
        $('draft').value = 'Thùng số 003 thuộc đơn nào?';
        $('send').click();
        if (!document.querySelector('.card b').textContent.includes('003')) throw Error('Code lost');
        $('leave').click();
        if ($('modes').hidden || $('conversation').children.length || $('draft').value || $('phraseSearch').value)
            throw Error('Session cleanup failed');
        return count;
        """#
        page.callAsyncJavaScript(script, arguments: [:], in: nil, in: .page) { result in
            let verdict: String
            switch result {
            case .success(let count):
                verdict = (count as? Int) == 12 ? "PASS" : "Unexpected preset count"
            case .failure(let error):
                verdict = "Failed simulator check: \(error)"
            }
            let url = URL(fileURLWithPath: NSTemporaryDirectory()).appendingPathComponent("onevoice-smoke.txt")
            do { try verdict.write(to: url, atomically: true, encoding: .utf8) }
            catch { NSLog("Could not write simulator check: %@", error.localizedDescription) }
        }
    }
}
#endif
