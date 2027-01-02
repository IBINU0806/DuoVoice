package app.onevoice.work;

import android.app.*;
import android.content.Intent;
import android.os.*;
import android.view.*;
import android.webkit.WebView;
import org.json.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicReference;

final class UiProbe {
    private final Instrumentation driver;
    private final WebView page;
    private UiProbe(Instrumentation driver,WebView page){this.driver=driver;this.page=page;}
    static WebView find(View v){
        if(v instanceof WebView)return (WebView)v;
        if(v instanceof ViewGroup)for(int i=0;i<((ViewGroup)v).getChildCount();i++){
            WebView w=find(((ViewGroup)v).getChildAt(i));if(w!=null)return w;
        }
        return null;
    }
    String js(String expression) throws Exception {
        CountDownLatch done=new CountDownLatch(1);
        AtomicReference<String> ref=new AtomicReference<>();
        driver.runOnMainSync(()->page.evaluateJavascript(expression,v->{ref.set(v);done.countDown();}));
        if(!done.await(5,TimeUnit.SECONDS))throw new TimeoutException(expression);
        return ref.get();
    }
    void until(String expression,long timeout) throws Exception {
        long end=SystemClock.elapsedRealtime()+timeout;
        do{
            if("true".equals(js(expression)))return;
            SystemClock.sleep(45);
        }while(SystemClock.elapsedRealtime()<end);
        throw new AssertionError("Timeout: "+expression+" "+js("document.body.innerText.slice(0,240)"));
    }
    void textTrials(JSONObject report) throws Exception {
        JSONArray rows;
        try(java.io.InputStream in=driver.getContext().getAssets().open("cases.json")){
            rows=new JSONArray(new java.util.Scanner(in,"UTF-8").useDelimiter("\\A").next());
        }
        JSONObject counts=new JSONObject();
        report.put("freeText",counts);
        JSONArray evidence=new JSONArray();
        report.put("trials",evidence);
        String[] languages={"vi","en","ko","zh"};
        JSONObject warnings=new JSONObject(),memory=new JSONObject(),duration=new JSONObject();
        report.put("alerts",warnings).put("pssKiB",memory).put("batchMs",duration);
        for(String src:languages)for(String dst:languages){
            if(src.equals(dst))continue;
            js("language('"+src+"');$('dst').value='"+dst+"';talkKeys()");
            int count=0,alerts=0,holdout=0;
            long started=SystemClock.elapsedRealtime();
            for(int i=0;i<rows.length();i++){
                JSONArray r=rows.getJSONArray(i);
                String suite=r.getString(0);
                if(!("test600".equals(suite)||"holdout".equals(suite))||
                    !src.equals(r.getString(2))||!dst.equals(r.getString(3)))continue;
                js("$('draft').value="+JSONObject.quote(r.getString(4))+";$('send').click()");
                until("jobs.size===0 && document.querySelector('.card b').textContent.trim().length>0 && "+
                    "document.querySelector('.card b').textContent!==t('unavailable')",12000);
                JSONArray result=new JSONArray(js("(()=>{const c=document.querySelector('.card');"+
                    "return [c.dataset.origin,c.querySelector('b').textContent,!!c.querySelector('.attention'),"+
                    "!!c.querySelector('[data-action=play]'),c.querySelector('p').textContent]})()"));
                if(!result.getString(4).equals(r.getString(4)))throw new AssertionError("Stale card");
                if(result.getBoolean(2)==result.getBoolean(3))throw new AssertionError("Wrong review gate");
                evidence.put(new JSONArray().put(suite).put(r.getString(1)).put(src).put(dst)
                    .put(result.getString(0)).put(result.getString(1)).put(result.getBoolean(2)));
                if("holdout".equals(suite)){holdout++;continue;}
                if(result.getBoolean(2))alerts++;
                counts.put(src+dst,++count);
                warnings.put(src+dst,alerts);
            }
            duration.put(src+dst,SystemClock.elapsedRealtime()-started);
            memory.put(src+dst,Debug.getPss());
            if(count!=50||holdout!=6)throw new AssertionError("Expected 50 cases for "+src+dst);
        }
    }
    static void conversation(Instrumentation driver,JSONObject report) throws Exception {
        if(!Build.PRODUCT.startsWith("sdk_"))throw new IllegalStateException("Emulator only");
        Activity activity=driver.startActivitySync(new Intent(driver.getTargetContext(),MainActivity.class)
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        try{
            AtomicReference<WebView> ref=new AtomicReference<>();
            driver.runOnMainSync(()->ref.set(find(activity.getWindow().getDecorView())));
            UiProbe p=new UiProbe(driver,ref.get());
            p.until("typeof ov==='function' && $('lang').value==='vi'",20000);
            // Exercise a real AudioRecord timeout on a silent emulator before injecting transcripts.
            p.js("begin('local');$('live').click();window.started=recording.ticket");
            p.until("live && recording && recording.ticket!==started",14000);
            p.until("!$('conversation').children.length",1000);
            p.js("$('live').click()");
            report.put("silentRearmed",true);
            // Only the microphone responses are scripted. Keep the real native MT and TTS.
            p.js("window.nativePost=post;window.voices=[];post=(op,...args)=>{"+
                 "if(op==='mic')return;if(op==='speak')voices.push(args[0]);nativePost(op,...args)};"+
                 "$('auto').checked=true;$('live').click()");
            p.js("window.last=recording.ticket;ov('detected',last,'vi');ov('heard',last,'Tôi làm việc ở đây.')");
            p.until("recording && recording.ticket!==last && $('auto').checked && voices[0]==='en-US'",18000);
            p.until("document.querySelector('.card b').innerText.length>0 && !jobs.size",1500);
            report.put("english",p.js("document.querySelector('.card b').innerText"));
            p.js("window.last=recording.ticket;ov('detected',last,'en');ov('heard',last,'I work here.')");
            p.until("recording && recording.ticket!==last && $('auto').checked && voices[1]==='vi-VN'",18000);
            report.put("vietnamese",p.js("document.querySelector('.card b').innerText"));
            p.js("$('auto').click();$('forceB').click();window.last=recording.ticket;ov('heard',last,WORDS[0].en)");
            p.until("recording && recording.ticket!==last && voices.length===2 && "+
                    "document.querySelector('.card b').innerText===WORDS[0].vi",4000);
            p.js("window.last=recording.ticket;$('live').click();ov('heard',last,'late')");
            p.until("!live && !recording && $('conversation').children.length===3",2000);
            report.put("mutedAndStopped",true);
        }finally{driver.runOnMainSync(activity::finish);}
    }

    static void soak(Instrumentation driver,JSONObject report) throws Exception {
        if(!Build.PRODUCT.startsWith("sdk_"))throw new IllegalStateException("Emulator only");
        Activity activity=driver.startActivitySync(new Intent(driver.getTargetContext(),MainActivity.class)
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        try{
            AtomicReference<WebView> ref=new AtomicReference<>();
            driver.runOnMainSync(()->{
                activity.getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                ref.set(find(activity.getWindow().getDecorView()));
            });
            UiProbe p=new UiProbe(driver,ref.get());
            p.until("typeof ov==='function'",20000);
            p.js("begin('local');$('auto').checked=false");
            JSONArray samples=new JSONArray();
            report.put("samples",samples);
            long start=SystemClock.elapsedRealtime();
            for(int i=0;i<180;i++){
                SystemClock.sleep(Math.max(0,start+i*10000L-SystemClock.elapsedRealtime()));
                long t=SystemClock.elapsedRealtime();
                p.js("(()=>{const [src,dst]=directions(codes)["+(i%12)+"];language(src);$('dst').value=dst;"+
                     "$('draft').value=examples[src];$('send').click()})()");
                p.until("role==='local' && !listening && jobs.size===0 && document.querySelector('.card:first-child b').textContent.trim().length>0 && "+
                    "document.querySelector('.card:first-child b').textContent!==t('unavailable') && $('conversation').children.length<=10",9000);
                samples.put(new JSONObject().put("index",i).put("ms",SystemClock.elapsedRealtime()-t).put("pssKiB",Debug.getPss()));
                if(i%6==5)try(java.io.FileOutputStream out=driver.getTargetContext().openFileOutput("soak-progress.json",0)){
                    out.write(report.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8));
                }
            }
            SystemClock.sleep(Math.max(0,start+1800000L-SystemClock.elapsedRealtime()));
            p.js("leave()");
            p.until("!role && !$('conversation').childElementCount && !listening",2000);
            report.put("elapsedMs",SystemClock.elapsedRealtime()-start);
        }finally{driver.runOnMainSync(activity::finish);}
    }
    // Fresh installation with no models, accounts or microphone permission.
    static void smoke(Instrumentation driver,JSONObject report) throws Exception {
        if(!Build.PRODUCT.startsWith("sdk"))throw new IllegalStateException("Emulator only");
        Intent launch=new Intent(driver.getTargetContext(),MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        Activity activity=driver.startActivitySync(launch);
        try{
            AtomicReference<WebView> ref=new AtomicReference<>();
            driver.runOnMainSync(()->ref.set(find(activity.getWindow().getDecorView())));
            UiProbe p=new UiProbe(driver,ref.get());
            if(ref.get()==null){
                if(WebView.getCurrentWebViewPackage()!=null)throw new AssertionError("Unexpected missing UI");
                driver.runOnMainSync(()->{
                    android.view.ViewGroup content=activity.findViewById(android.R.id.content);
                    Phrasebook book=(Phrasebook)((ViewGroup)content.getChildAt(0)).getChildAt(0);
                    int total=book.list.getCount();
                    if(total!=60)throw new AssertionError("Fallback list size "+total);
                    android.widget.LinearLayout line=(android.widget.LinearLayout)book.getChildAt(2);
                    ((android.widget.Spinner)line.getChildAt(0)).setSelection(0);
                });
                driver.waitForIdleSync();
                driver.runOnMainSync(()->{
                    android.view.ViewGroup content=activity.findViewById(android.R.id.content);
                    Phrasebook book=(Phrasebook)((ViewGroup)content.getChildAt(0)).getChildAt(0);
                    android.widget.LinearLayout line=(android.widget.LinearLayout)book.getChildAt(2);
                    ((android.widget.Spinner)line.getChildAt(2)).setSelection(1);
                });
                driver.waitForIdleSync();
                driver.runOnMainSync(()->{
                    android.view.ViewGroup content=activity.findViewById(android.R.id.content);
                    Phrasebook book=(Phrasebook)((ViewGroup)content.getChildAt(0)).getChildAt(0);
                    book.query.setText("toi chua hieu");
                    if(book.list.getCount()!=1)throw new AssertionError("Vietnamese search");
                    ViewGroup cell=(ViewGroup)book.list.getAdapter().getView(0,null,book.list);
                    if(!((android.widget.TextView)cell.getChildAt(1)).getText().toString().contains("understand"))
                        throw new AssertionError("Language swap");
                    book.query.setText("");
                    if(book.list.getCount()!=60)throw new AssertionError("Clear");
                });
                report.put("fallback",true).put("rows",60).put("search",true);
                return;
            }
            report.put("webview",WebView.getCurrentWebViewPackage().versionName);
            p.until("typeof ov==='function' && document.getElementById('lang').value==='vi'",20000);
            p.until("document.body.scrollWidth<=window.innerWidth+1",2000);
            p.js("begin('local');$('auto').checked=false");
            String[] languages={"vi","en","ko","zh"};
            int count=0;
            for(String from:languages)for(String to:languages){
                if(from.equals(to))continue;
                p.js("language('"+from+"');$('dst').value='"+to+"';$('phrases').children[0].click();$('send').click()");
                p.until("document.querySelector('.card b').textContent===WORDS[0][$('dst').value] && jobs.size===0",2000);
                p.until("document.body.scrollWidth<=window.innerWidth+1",2000);
                count++;
            }
            report.put("presets",count);
            p.js("language('vi');$('phraseSearch').value='toi chua hieu';$('phraseSearch').oninput()");
            p.until("$('phrases').children.length===1 && $('phrases').firstChild.textContent===WORDS[0].vi",2000);
            report.put("search",true);
            p.js("language('vi');$('dst').value='ko';$('draft').value='Thùng số 003 thuộc đơn nào?';$('send').click()");
            p.until("document.querySelector('.card').dataset.origin==='work' && document.querySelector('.card b').textContent.includes('003')",2000);
            p.js("$('leave').click()");
            p.until("!$('modes').hidden && !$('conversation').children.length && !$('draft').value",2000);
            report.put("codeAndExit",true);
        }finally{driver.runOnMainSync(activity::finish);}
    }
    static void test(Instrumentation driver,JSONObject report) throws Exception {
        if(!Build.PRODUCT.startsWith("sdk_"))throw new IllegalStateException("Emulator only");
        Intent launch=new Intent(driver.getTargetContext(),MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        Activity activity=driver.startActivitySync(launch);
        try{
            AtomicReference<WebView> ref=new AtomicReference<>();
            driver.runOnMainSync(()->ref.set(find(activity.getWindow().getDecorView())));
            UiProbe p=new UiProbe(driver,ref.get());
            p.until("typeof ov==='function' && document.getElementById('lang').value==='vi'",20000);
            p.js("$('readiness').open=true;$('prepare').click()");
            p.until("!$('prepare').disabled && packStatus.size===12",90000);
            report.put("packs",p.js("Array.from(packStatus.values()).filter(s=>s==='✓').length"));
            if(!"12".equals(report.getString("packs")))throw new AssertionError("Offline models unavailable");
            p.until("$('modelList').children.length===3",8000);
            p.js("$('modelList').firstElementChild.click()");
            p.until("!$('removePrompt').hidden",1000);
            p.js("$('keepModel').click()");
            p.until("$('removePrompt').hidden && $('modelList').children.length===3",1000);
            report.put("modelManagement",true);
            p.js("$('pairChoice').value='ko-zh';$('pairOnly').click()");
            p.until("!$('prepare').disabled && $('notice').textContent.includes('2/2')",12000);
            report.put("pairOnly",true);
            p.js("$('deviceCheck').click()");
            p.until("!$('deviceCheck').disabled && $('deviceStatus').innerText.includes(t('audioNote'))",10000);
            report.put("audioCheck",p.js("$('deviceStatus').textContent"));
            p.js("$('micCheck').click()");
            p.until("!$('micCheck').disabled",16000);
            report.put("mic",p.js("$('micStatus').textContent"));
            p.until("$('micStatus').textContent===t('silent') || $('micStatus').textContent===t('micDone')",1000);
            p.js("begin('local');$('auto').checked=false;$('draft').value='Tôi làm việc ở đây.';$('send').click()");
            p.until("jobs.size===0 && !!document.querySelector('.card b')",15000);
            report.put("free",p.js("document.querySelector('.card b').textContent"));
            p.until("!!document.querySelector('.card small:nth-last-child(1)') && document.querySelector('.card b').textContent.trim().length>0",1000);
            p.js("$('draft').value='Thùng số 3 thuộc đơn nào?';$('dst').value='ko';$('send').click()");
            p.until("jobs.size===0",15000);
            p.until("document.querySelector('.card').dataset.origin==='work' && document.querySelector('.card b').textContent.includes('3번')",3000);
            report.put("workCard",true);
            // Fail the first request synchronously. The repair probe and retry both run on ML Kit.
            p.js("language('vi');$('dst').value='en';$('draft').value='Tôi làm việc ở đây.';$('send').click();"+
                "ov('unavailable',String(counter),'');$('draft').value='next';"+
                "document.querySelector('.card [data-action=repairPack]').click()");
            p.until("!probes.size && !jobs.size && !!document.querySelector('.card:first-child [data-action=play]')"+
                " && $('draft').value==='next' && $('conversation').children.length===3",15000);
            report.put("repairRetry",true);
            // Exercise the review gate independently of changes to downloaded translation models.
            p.js("present({src:'vi',text:'Ghi chú hàng số 003',index:-1},'ko');ov('translated',String(counter),'메모')");
            report.put("flagged",p.js("!!document.querySelector('.card .attention')"));
            p.until("!!document.querySelector('.card:first-child .attention') && !document.querySelector('.card:first-child > button:first-child')",1000);
            p.textTrials(report);
            p.js("language('vi')");
            p.js("$('leave').click()");
            p.until("!role && !$('conversation').childElementCount",5000);
            report.put("loops",p.js("(()=>{for(let i=0;i<50;i++){begin('local');leave()}return document.querySelectorAll('.card').length===0 && !role})()"));
            if(!"true".equals(report.getString("loops")))throw new AssertionError("Conversation state leaked");
            p.js("begin('cast')");
            p.until("$('notice').textContent.includes('Google Play')",10000);
            report.put("missingGmsFallback",true);
        }finally{driver.runOnMainSync(activity::finish);}
    }
}
